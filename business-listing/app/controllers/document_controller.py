import io

from flask import abort, current_app, flash, g, redirect, request, send_file, url_for
from werkzeug.exceptions import RequestEntityTooLarge

from app.controllers.base_controller import BaseController
from app.models import ActivityLog, Document, DocumentLog, Listing, NdaSignature, Notification
from app.models.services.file_vault import DamagedFile, FileVault


class DocumentController(BaseController):
    """Private files of a listing: upload, share, open and the log. The rules come from Sahil's documents module."""

    @staticmethod
    def _vault():
        return FileVault(current_app.config["DOCUMENT_KEY"])

    def _load(self, document_id, owner_only=False):
        """404 for others, so nobody can find out which documents exist. The seller sees that somebody tried."""
        document = Document.find_by_id(document_id)
        if document is None:
            abort(404)
        allowed = document.seller_id == g.user.id if owner_only else document.can_be_opened_by(g.user.id)
        if not allowed:
            DocumentLog.record(document, g.user.id, "denied", self._client_ip())
            abort(404)
        return document

    def index(self):
        signers = {}
        for signature in NdaSignature.received_by(g.user.id):
            signers.setdefault(signature.listing_id, []).append(signature)
        return self._render("documents.html", mine=Document.of_seller(g.user.id), shared=Document.shared_with(g.user.id),
                            chosen=Document.chosen_people(g.user.id), signers=signers,
                            log=DocumentLog.for_owner(g.user.id), listings=Listing.by_seller(g.user.id),
                            kinds=Document.CATEGORIES, audiences=Document.AUDIENCES, max_bytes=Document.MAX_BYTES,
                            accept=",".join("." + ending for ending in Document.TYPES))

    def upload(self):
        request.max_content_length = Document.MAX_BYTES + 64 * 1024  # other forms keep the small limit of the app
        try:
            self._verify_csrf()
            file = request.files.get("file")
        except RequestEntityTooLarge:
            flash("The file is too large. The limit is 5 MB.", "error")
            return redirect(url_for("document.index"))
        listing_id = request.form.get("listing_id", "")
        listing = Listing.find_by_id(int(listing_id)) if listing_id.isdecimal() and len(listing_id) < 10 else None
        if listing is None or not listing.is_owned_by(g.user):
            abort(404)
        name, data = Document.clean_name(file.filename if file else ""), file.read() if file else b""
        category, audience = request.form.get("category"), request.form.get("audience")
        problem = Document.problem_with(name, data)
        if category not in Document.CATEGORIES or audience not in ("nda", "private"):
            problem = problem or "Choose what kind of document it is and who can open it."
        if problem:
            flash(problem, "error")
            return redirect(url_for("document.index"))
        document = Document.add(self._vault(), listing.id, name, category, audience, data)
        DocumentLog.record(document, g.user.id, "uploaded", self._client_ip())
        ActivityLog.record(g.user.id, "document_upload", self._client_ip(), name)
        self._tell(document, document.readers())
        flash("Document encrypted and saved.", "success")
        return redirect(url_for("document.index"))

    @staticmethod
    def _tell(document, people):
        for user_id in people:
            Notification.send(user_id, "document", "A new document is ready for you", url_for("document.index"),
                              f"{document.title}: {document.name}")

    def open(self, document_id):
        document = self._load(document_id)
        download = "download" in request.args or not document.can_preview
        try:
            data = document.content(self._vault())
        except DamagedFile:
            flash("This file is damaged, or it was saved with another key.", "error")
            return redirect(url_for("document.index"))
        DocumentLog.record(document, g.user.id, "downloaded" if download else "viewed", self._client_ip())
        return send_file(io.BytesIO(data), mimetype=document.mime, as_attachment=download, download_name=document.name)

    def access(self, document_id):
        self._verify_csrf()
        document = self._load(document_id, owner_only=True)
        audience = request.form.get("audience")
        if audience not in Document.AUDIENCES:
            abort(400, "Choose who can open it.")
        before = document.readers()
        document.set_audience(audience, {int(value) for value in request.form.getlist("people") if value.isdecimal()})
        document = Document.find_by_id(document.id)
        DocumentLog.record(document, g.user.id, "access", self._client_ip())
        self._tell(document, document.readers() - before)
        flash("Saved who can open this document.", "success")
        return redirect(url_for("document.index"))

    def delete(self, document_id):
        self._verify_csrf()
        document = self._load(document_id, owner_only=True)
        document.delete()
        DocumentLog.record(document, g.user.id, "deleted", self._client_ip())
        ActivityLog.record(g.user.id, "document_delete", self._client_ip(), document.name)
        flash("Document deleted.", "success")
        return redirect(url_for("document.index"))
