import base64
import json
import os
import secrets
import string
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id


SALT_SIZE = 16


def derive_key(master_password: str, salt: bytes) -> bytes:
    kdf = Argon2id(
        salt=salt,
        length=32,
        iterations=3,
        lanes=4,
        memory_cost=65536,
    )
    return base64.urlsafe_b64encode(kdf.derive(master_password.encode('utf-8')))


def load_vault(path: Path, master_password: str) -> dict:
    data = path.read_bytes()
    if len(data) <= SALT_SIZE:
        raise ValueError('Vault file is incomplete.')
    salt, token = data[:SALT_SIZE], data[SALT_SIZE:]
    plaintext = Fernet(derive_key(master_password, salt)).decrypt(token)
    vault = json.loads(plaintext)
    if not isinstance(vault, dict):
        raise ValueError('Unexpected vault format.')
    return vault


def save_vault(path: Path, vault: dict, master_password: str) -> None:
    salt = os.urandom(SALT_SIZE)
    token = Fernet(derive_key(master_password, salt)).encrypt(
        json.dumps(vault).encode('utf-8')
    )
    # Replace the original file only after a complete new file is written.
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='wb', dir=path.parent, prefix='.vault-', delete=False
        ) as temp:
            temp_name = temp.name
            os.chmod(temp_name, 0o600)
            temp.write(salt + token)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, path)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def generate_password(length: int = 27) -> str:
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))
