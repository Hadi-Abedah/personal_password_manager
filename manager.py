import base64
import getpass
import json
import os
import secrets
import string
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

VAULT_PATH = Path(__file__).with_name('passwords.vault')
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


def load_vault(master_password: str) -> dict:
    data = VAULT_PATH.read_bytes()
    if len(data) <= SALT_SIZE:
        raise ValueError('Vault file is incomplete.')
    salt, token = data[:SALT_SIZE], data[SALT_SIZE:]
    plaintext = Fernet(derive_key(master_password, salt)).decrypt(token)
    vault = json.loads(plaintext)
    if not isinstance(vault, dict):
        raise ValueError('Unexpected vault format.')
    return vault


def save_vault(vault: dict, master_password: str) -> None:
    salt = os.urandom(SALT_SIZE)
    token = Fernet(derive_key(master_password, salt)).encrypt(
        json.dumps(vault).encode('utf-8')
    )
    # Replace the original file only after a complete new file is written.
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='wb', dir=VAULT_PATH.parent, prefix='.vault-', delete=False
        ) as temp:
            temp_name = temp.name
            os.chmod(temp_name, 0o600)
            temp.write(salt + token)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, VAULT_PATH)
    finally:
        if temp_name and os.path.exists(temp_name):
            os.unlink(temp_name)


def generate_password(length: int = 27) -> str:
    alphabet = string.ascii_letters + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))


def save_manually(vault: dict, master: str) -> None:
    site = input('Account/site label: ').strip()
    if not site:
        print('A label is required.')
        return
# I commented this to enable overwriting
#    if site in vault:
#        print('That label already exists.')
#        return

    username = input('Username: ').strip()
    password = getpass.getpass('Existing account password (hidden): ')
    if not password:
        print('Password cannot be empty.')
        return

    entry = {'username': username, 'password': password}
    updated_vault = vault.copy()
    updated_vault[site] = entry
    try:
        save_vault(updated_vault, master)
    except OSError:
        print('Unable to save the vault. Please try again.')
        return

    vault[site] = entry
    print(f'Saved the existing password for {site}.')


def main():
    print('=== Local Password Vault ===')
    first_run = not VAULT_PATH.exists()
    if first_run:
        print('New vault: choose a strong, unique master password.')
        master = getpass.getpass('New master password: ')
        confirm = getpass.getpass('Confirm master password: ')
        if not master or master != confirm:
            print('Master passwords do not match, or are empty.')
            return
        vault = {}
        save_vault(vault, master)
        print('Encrypted vault created.')
    else:
        master = getpass.getpass('Master password: ')
        try:
            vault = load_vault(master)
        except (InvalidToken, ValueError, json.JSONDecodeError) as exc:
            print('Unable to unlock vault: incorrect password or invalid file.')
            return

    while True:
        print('\n1. Generate and save password')
        print('2. Retrieve password')
        print('3. List saved account names')
        print('4. Exit')
        print('5. Save an existing password')
        choice = input('Choose: ').strip()
        if choice == '1':
            site = input('Account/site label: ').strip()
            if not site:
                print('A label is required.')
                continue
            if site in vault:
                print('That label already exists; refusing to overwrite it.')
                continue
            username = input('Username: ').strip()
            password = generate_password()
            vault[site] = {'username': username, 'password': password}
            save_vault(vault, master)
            print(f'Saved a new 27-character password for {site}.')
            print('Retrieve it using option 2 when you need it.')
        elif choice == '2':
            site = input('Account/site label: ').strip()
            item = vault.get(site)
            if item is None:
                print('Account not found.')
            else:
                print('Username:', item['username'])
                print('Password:', item['password'])
                print('Warning: visible on screen and potentially in terminal scrollback.')
        elif choice == '3':
            print('\n'.join(sorted(vault)) or '(empty vault)')
        elif choice == '4':
            break
        elif choice == '5':
            save_manually(vault, master)
        else:
            print('Unknown option.')


if __name__ == '__main__':
    main()


