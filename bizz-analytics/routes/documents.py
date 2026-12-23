"""US-12 Secure Documents: encrypted upload, sharing, access control and activity log.

Self-contained: creates its own tables, key and storage folder. Nothing else needs editing.
"""
import io
import os
import secrets

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from flask import (Blueprint, abort, current_app, flash, g, redirect,
                   render_template, request, send_file, url_for)

from database.db import execute, get_db, now_iso, query_all, query_one
from utils.decorators import login_required

bp = Blueprint("documents", __name__, url_prefix="/documents")

MAX_FILE_BYTES = 10 * 1024 * 1024
CATEGORIES = ("Financial", "Legal", "Contract")
# extension -> (mime type, required first bytes, can be previewed in the browser)
TYPES = {
    "pdf": ("application/pdf", b"%PDF-", True),
    "png": ("image/png", b"\x89PNG", True),
    "jpg": ("image/jpeg", b"\xff\xd8\xff", True),
    "jpeg": ("image/jpeg", b"\xff\xd8\xff", True),
    "txt": ("text/plain", b"", True),
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK", False),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", b"PK", False),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    category TEXT NOT NULL,
    stored_name TEXT NOT NULL UNIQUE,
    size INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS document_shares (
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    PRIMARY KEY (document_id, user_id)
);
-- No foreign keys on purpose: the log must survive when a document is deleted.
CREATE TABLE IF NOT EXISTS document_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    owner_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    actor_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT '',
    ip TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


# ---------------------------------------------------------------- setup
def init_documents(app):
    """Create tables, the encrypted storage folder and the encryption key."""
    folder = app.config.setdefault(
        "DOCUMENT_FOLDER", os.path.join(app.root_path, "secure_storage"))
    os.makedirs(folder, exist_ok=True)

    # Keeps encrypted files and the key out of Git without touching the team's .gitignore.
    ignore = os.path.join(folder, ".gitignore")
    if not os.path.exists(ignore):
        with open(ignore, "w") as f:
            f.write("*\n")

    env_key = os.environ.get("DOCUMENTS_KEY")
    if env_key:
        key = bytes.fromhex(env_key)
    else:
        path = os.path.join(folder, "documents.key")
        if not os.path.exists(path):
            with open(path, "xb") as f:
                f.write(AESGCM.generate_key(bit_length=256))
        with open(path, "rb") as f:
            key = f.read()
    if len(key) != 32:
        raise RuntimeError("The document encryption key must be 32 bytes (64 hex characters).")
    app.config["DOCUMENT_KEY"] = key

    with app.app_context():
        get_db().executescript(SCHEMA)
        get_db().commit()


@bp.before_request
def allow_larger_uploads():
    # The app-wide limit is 3 MB (avatars). Raise it for this module only.
    request.max_content_length = MAX_FILE_BYTES + 64 * 1024


@bp.errorhandler(413)
def file_too_large(_e):
    flash("File is too large. The maximum is 10 MB.", "error")
    return redirect(url_for("documents.index"))


# ---------------------------------------------------------------- helpers
def _log(doc, action, detail=""):
    execute(
        """INSERT INTO document_log (document_id, owner_id, filename, actor_id,
                                     action, detail, ip, created_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        (doc["id"], doc["owner_id"], doc["filename"], g.user["id"], action, detail,
         request.remote_addr or "", now_iso()))


def _get_document(doc_id, owner_only=False):
    """Return the document only if the signed-in user may access it, else 404."""
    doc = query_one("SELECT * FROM documents WHERE id = ?", (doc_id,))
    if doc is None:
        abort(404)
    allowed = doc["owner_id"] == g.user["id"]
    if not allowed and not owner_only:
        allowed = query_one(
            "SELECT 1 FROM document_shares WHERE document_id = ? AND user_id = ?",
            (doc_id, g.user["id"])) is not None
    if not allowed:
        _log(doc, "denied")
        abort(404)          # 404, so outsiders cannot tell which documents exist
    return doc


def _path(stored_name):
    return os.path.join(current_app.config["DOCUMENT_FOLDER"], stored_name)


def _extension(filename):
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


# ---------------------------------------------------------------- pages
@bp.route("")
@login_required
def index():
    uid = g.user["id"]
    mine = query_all("SELECT * FROM documents WHERE owner_id = ? ORDER BY id DESC", (uid,))
    shared = query_all(
        """SELECT d.*, u.name AS owner_name FROM documents d
           JOIN document_shares s ON s.document_id = d.id
           JOIN users u ON u.id = d.owner_id
           WHERE s.user_id = ? ORDER BY d.id DESC""", (uid,))
    shares = {}
    for row in query_all(
            """SELECT s.document_id, u.id AS user_id, u.email FROM document_shares s
               JOIN users u ON u.id = s.user_id
               JOIN documents d ON d.id = s.document_id WHERE d.owner_id = ?""", (uid,)):
        shares.setdefault(row["document_id"], []).append(row)
    log = query_all(
        """SELECT l.*, u.name AS actor_name, u.email AS actor_email FROM document_log l
           LEFT JOIN users u ON u.id = l.actor_id
           WHERE l.owner_id = ? ORDER BY l.id DESC LIMIT 100""", (uid,))
    previewable = {ext for ext, t in TYPES.items() if t[2]}
    return render_template(
        "documents.html", title="Documents", active="documents", user=g.user,
        mine=mine, shared=shared, shares=shares, log=log,
        categories=CATEGORIES, previewable=previewable,
        accept=",".join("." + e for e in TYPES))


@bp.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("file")
    category = request.form.get("category", "")
    name = os.path.basename((file.filename or "").replace("\\", "/")).strip() if file else ""
    name = "".join(c for c in name if c.isprintable())[-150:]
    ext = _extension(name)

    error = None
    data = file.read() if file else b""
    if not name or not data:
        error = "Choose a file that is not empty."
    elif category not in CATEGORIES:
        error = "Choose a category."
    elif ext not in TYPES:
        error = "Allowed file types: PDF, DOCX, XLSX, PNG, JPG, TXT."
    elif not data.startswith(TYPES[ext][1]):
        error = "The file content does not match its extension."
    elif len(data) > MAX_FILE_BYTES:
        error = "File is too large. The maximum is 10 MB."
    if error:
        flash(error, "error")
        return redirect(url_for("documents.index"))

    stored = secrets.token_hex(16)
    nonce = os.urandom(12)
    # AES-256-GCM. The stored name is authenticated too, so files cannot be swapped.
    encrypted = AESGCM(current_app.config["DOCUMENT_KEY"]).encrypt(nonce, data, stored.encode())
    with open(_path(stored), "wb") as f:
        f.write(nonce + encrypted)

    try:
        doc_id = execute(
            """INSERT INTO documents (owner_id, filename, category, stored_name, size, created_at)
               VALUES (?,?,?,?,?,?)""",
            (g.user["id"], name, category, stored, len(data), now_iso())).lastrowid
    except Exception:
        os.remove(_path(stored))
        raise
    _log({"id": doc_id, "owner_id": g.user["id"], "filename": name}, "uploaded")
    flash("Document uploaded and encrypted.", "success")
    return redirect(url_for("documents.index"))


def _serve(doc_id, preview):
    doc = _get_document(doc_id)
    mime, _magic, can_preview = TYPES[_extension(doc["filename"])]
    if preview and not can_preview:
        abort(404)
    try:
        with open(_path(doc["stored_name"]), "rb") as f:
            blob = f.read()
        data = AESGCM(current_app.config["DOCUMENT_KEY"]).decrypt(
            blob[:12], blob[12:], doc["stored_name"].encode())
    except (OSError, InvalidTag):
        flash("This file is missing, damaged, or was encrypted with another key.", "error")
        return redirect(url_for("documents.index"))
    _log(doc, "viewed" if preview else "downloaded")
    return send_file(io.BytesIO(data), mimetype=mime, as_attachment=not preview,
                     download_name=doc["filename"], max_age=0)


@bp.route("/<int:doc_id>/view")
@login_required
def view(doc_id):
    return _serve(doc_id, preview=True)


@bp.route("/<int:doc_id>/download")
@login_required
def download(doc_id):
    return _serve(doc_id, preview=False)


@bp.route("/<int:doc_id>/share", methods=["POST"])
@login_required
def share(doc_id):
    doc = _get_document(doc_id, owner_only=True)
    email = request.form.get("email", "").strip()
    other = query_one("SELECT id, email FROM users WHERE email = ?", (email,))
    if other is None:
        flash("No registered user has that email.", "error")
    elif other["id"] == g.user["id"]:
        flash("You already own this document.", "error")
    else:
        cur = execute(
            "INSERT OR IGNORE INTO document_shares (document_id, user_id, created_at) VALUES (?,?,?)",
            (doc_id, other["id"], now_iso()))
        if cur.rowcount:
            _log(doc, "shared", other["email"])
        flash("Access granted.", "success")
    return redirect(url_for("documents.index"))


@bp.route("/<int:doc_id>/revoke/<int:user_id>", methods=["POST"])
@login_required
def revoke(doc_id, user_id):
    doc = _get_document(doc_id, owner_only=True)
    other = query_one("SELECT email FROM users WHERE id = ?", (user_id,))
    cur = execute("DELETE FROM document_shares WHERE document_id = ? AND user_id = ?",
                  (doc_id, user_id))
    if cur.rowcount and other:
        _log(doc, "access removed", other["email"])
        flash("Access removed.", "success")
    return redirect(url_for("documents.index"))


@bp.route("/<int:doc_id>/delete", methods=["POST"])
@login_required
def delete(doc_id):
    doc = _get_document(doc_id, owner_only=True)
    execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    if os.path.exists(_path(doc["stored_name"])):
        os.remove(_path(doc["stored_name"]))
    _log(doc, "deleted")
    flash("Document deleted.", "success")
    return redirect(url_for("documents.index"))