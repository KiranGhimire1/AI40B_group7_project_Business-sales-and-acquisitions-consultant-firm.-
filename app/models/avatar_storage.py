"""
============================================================
  OOP Concept: ENCAPSULATION (Profile photo storage)
============================================================
  - AvatarStorage hides HOW a photo is checked and saved.
  - The controller only calls save() and remove().
  - Private methods (__detect_type, __folder) cannot be used
    from outside the class.
============================================================
"""

import os
import secrets

from flask import current_app


class AvatarError(Exception):
    """A photo that cannot be accepted. Carries the message for the person."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message


class AvatarStorage:
    """Saves and removes profile photos on disk (static/uploads/avatars)."""

    MAX_BYTES = 2 * 1024 * 1024   # 2 MB

    @staticmethod
    def __detect_type(head):
        """Real image type from the first bytes. The file name is never trusted."""
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"
        if head.startswith(b"\xff\xd8\xff"):
            return "jpg"
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            return "webp"
        return None

    @staticmethod
    def __folder():
        return os.path.join(current_app.static_folder, "uploads", "avatars")

    def save(self, upload, user_id):
        """Check and store an uploaded file. Returns the new file name; raises AvatarError."""
        if upload is None or not upload.filename:
            raise AvatarError("Choose an image to upload.")
        raw = upload.read(self.MAX_BYTES + 1)
        if len(raw) > self.MAX_BYTES:
            raise AvatarError("Image is too large. Maximum size is 2 MB.")
        extension = self.__detect_type(raw[:12])
        if extension is None:
            raise AvatarError("Unsupported file. Upload a PNG, JPG or WEBP image.")

        filename = f"{user_id}_{secrets.token_hex(8)}.{extension}"
        os.makedirs(self.__folder(), exist_ok=True)
        with open(os.path.join(self.__folder(), filename), "wb") as handle:
            handle.write(raw)
        return filename

    def remove(self, filename):
        """Delete an old photo (ignore it if the file is already gone)."""
        if filename:
            try:
                os.remove(os.path.join(self.__folder(), os.path.basename(filename)))
            except OSError:
                pass
