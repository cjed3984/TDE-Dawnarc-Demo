"""Hash de contraseñas con scrypt (stdlib). Solo stdlib: lo usa también scripts/hash_password.py."""

from __future__ import annotations

import hashlib
import hmac
import secrets

# Formato: scrypt:<sal hex>:<hash hex>. Sin «$», para no tener que escaparlo en el .env de compose.
_N, _R, _P, _LEN = 2**14, 8, 1, 32


def _derive(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=_LEN)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt:{salt.hex()}:{_derive(password, salt).hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, hash_hex = stored.split(":")
        if scheme != "scrypt":
            return False
        expected = bytes.fromhex(hash_hex)
        return hmac.compare_digest(_derive(password, bytes.fromhex(salt_hex)), expected)
    except ValueError:  # hash mal formado: nunca deja entrar
        return False
