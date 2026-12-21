
"""Profile service: handles profile photo file operations."""

import os
import secrets

from flask import current_app

from app.models.user import User


class ProfileService:
    """Handles profile avatar uploads and removal."""

    @staticmethod
    def detect_image_extension(head: bytes):
        """Detect image type using file signatures, not filenames."""
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return "png"

        if head.startswith(b"\xff\xd8\xff"):
            return "jpg"

        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            return "webp"

        return None

    @staticmethod
    def remove_avatar_file(filename):
        """Remove an existing avatar file."""
        if filename:
            try:
                upload_folder = os.path.realpath(
                    current_app.config["UPLOAD_FOLDER"]
                )
                safe_name = os.path.basename(filename)

                if safe_name != filename:
                    return

                path = os.path.realpath(
                    os.path.join(upload_folder, safe_name)
                )

                if os.path.commonpath([upload_folder, path]) != upload_folder:
                    return

                if os.path.isfile(path):
                    os.remove(path)
            except (OSError, ValueError):
                pass

    @staticmethod
    def upload_avatar(user):
        """Save a new avatar and update the user's database record."""
        max_bytes = current_app.config["MAX_AVATAR_BYTES"]

        raw = user["file"].read(max_bytes + 1)

        if len(raw) > max_bytes:
            return False, "Image is too large. Maximum size is 2 MB.", 413

        extension = ProfileService.detect_image_extension(raw[:12])

        if extension is None:
            return (
                False,
                "Unsupported file. Upload a PNG, JPG or WEBP image.",
                415,
            )

        filename = (
            f"{user['id']}_{secrets.token_hex(8)}.{extension}"
        )

        upload_folder = current_app.config["UPLOAD_FOLDER"]
        os.makedirs(upload_folder, exist_ok=True)

        file_path = os.path.join(upload_folder, filename)

        with open(file_path, "wb") as avatar_file:
            avatar_file.write(raw)

        ProfileService.remove_avatar_file(user["avatar"])
        User.update_avatar(user["id"], filename)

        return True, filename, 200

    @staticmethod
    def delete_avatar(user):
        """Delete the avatar file and clear its database reference."""
        ProfileService.remove_avatar_file(user["avatar"])
        User.remove_avatar(user["id"])
        return True
