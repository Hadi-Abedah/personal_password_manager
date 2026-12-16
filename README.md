# personal_password_manager

A local password manager with a terminal interface.

```powershell
python -m pip install -r requirements.txt
python main.py
```

The app stores its encrypted vault in `passwords.vault` next to `main.py`.
`core/vault.py` handles encryption, storage, and password generation. `ui/cli.py`
handles terminal prompts and the menu.

## PySide6 vault viewer

```powershell
python -m pip install PySide6
python -m ui.gui
```

Enter your master password to view the account labels and usernames in your
existing vault. Select **Show** beside an account to reveal its password in a
separate dialog. Use `python main.py` to create a vault or change entries.
