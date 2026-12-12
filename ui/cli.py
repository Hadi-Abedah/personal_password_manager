import getpass
from pathlib import Path

from cryptography.fernet import InvalidToken

from core.vault import generate_password, load_vault, save_vault



def main(path: Path) -> None:
    print('=== Local Password Vault ===')
    first_run = not path.exists()
    if first_run:
        print('New vault: choose a strong, unique master password.')
        master = getpass.getpass('New master password: ')
        confirm = getpass.getpass('Confirm master password: ')
        if not master or master != confirm:
            print('Master passwords do not match, or are empty.')
            return
        vault = {}
        save_vault(path, vault, master)
        print('Encrypted vault created.')
    else:
        master = getpass.getpass('Master password: ')
        try:
            vault = load_vault(path, master)
        except (InvalidToken, ValueError):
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
            updated_vault = vault.copy()
            updated_vault[site] = {'username': username, 'password': password}
            try:
                save_vault(path, updated_vault, master)
            except OSError:
                print('Unable to save the vault. Please try again.')
                continue
            vault = updated_vault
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
            #save_manually(path, vault, master) ## to be removed!!
            site = input('Account/site label: ').strip()
            if not site:
                print('A label is required.')
                continue
            username = input('Username: ').strip()
            password = getpass.getpass('Existing account password (hidden): ')
            if not password:
                print('Password cannot be empty.')
                continue
            entry = {'username': username, 'password': password}
            updated_vault = vault.copy()
            updated_vault[site] = entry
            try:
                save_vault(path, updated_vault, master)
            except OSError:
                print('Unable to save the vault. Please try again.')
                continue
            vault = updated_vault
            print(f'Saved the existing password for {site}.')
        else:
            print('Unknown option.')
