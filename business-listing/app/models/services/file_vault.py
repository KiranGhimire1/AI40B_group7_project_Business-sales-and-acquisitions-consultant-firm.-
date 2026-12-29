"""Encrypts files before they are stored, and notices when a stored file was changed."""
import hashlib
import hmac
import os


class DamagedFile(Exception):
    """The stored bytes are not the ones that were saved, or they were saved with another key."""


class FileVault:
    """AES-256 by MySQL, so no extra Python package is needed, and a seal (HMAC) checked before opening.

    Both keys come from one secret that is kept outside the database: a stolen copy of the database alone
    does not show the files.
    """

    MODE = "SET SESSION block_encryption_mode = 'aes-256-cbc'"  # the pool resets this when the connection goes back

    def __init__(self, secret):
        self.__lock = self.__part(secret, b"encrypt")
        self.__sealing = self.__part(secret, b"seal")

    @staticmethod
    def __part(secret, purpose):
        return hmac.new(secret.encode(), purpose, hashlib.sha256).digest()

    def __seal(self, iv, locked):
        return hmac.new(self.__sealing, iv + locked, hashlib.sha256).digest()

    def lock(self, cur, data):
        """(iv, seal, encrypted bytes)"""
        iv = os.urandom(16)
        cur.execute(self.MODE)
        cur.execute("SELECT AES_ENCRYPT(%s, %s, %s) AS locked", (data, self.__lock, iv))
        locked = bytes(cur.fetchone()["locked"])
        return iv, self.__seal(iv, locked), locked

    def open(self, cur, iv, seal, locked):
        iv, locked = bytes(iv), bytes(locked)
        if not hmac.compare_digest(bytes(seal), self.__seal(iv, locked)):
            raise DamagedFile
        cur.execute(self.MODE)
        cur.execute("SELECT AES_DECRYPT(%s, %s, %s) AS data", (locked, self.__lock, iv))
        return bytes(cur.fetchone()["data"])
