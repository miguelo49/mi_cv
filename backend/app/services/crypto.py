"""Local encryption for API keys."""

from __future__ import annotations

from cryptography.fernet import Fernet

from app.config import SECRET_FILE


def _get_fernet() -> Fernet:
    if not SECRET_FILE.exists():
        key = Fernet.generate_key()
        SECRET_FILE.write_bytes(key)
        SECRET_FILE.chmod(0o600)
    else:
        key = SECRET_FILE.read_bytes()
    return Fernet(key)


def encrypt_value(value: str) -> str:
    return _get_fernet().encrypt(value.encode()).decode()


def decrypt_value(encrypted: str) -> str:
    return _get_fernet().decrypt(encrypted.encode()).decode()


def mask_api_key(api_key: str) -> str:
    if len(api_key) <= 8:
        return "****"
    return f"{api_key[:4]}...{api_key[-4:]}"
