"""App-level encryption for raw documents and the secret vault (Fernet: AES-128-CBC + HMAC)."""

from cryptography.fernet import Fernet


class FernetCipher:
    def __init__(self, key: str) -> None:
        self._fernet = Fernet(key.encode())

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, token: str) -> str:
        return self._fernet.decrypt(token.encode()).decode()
