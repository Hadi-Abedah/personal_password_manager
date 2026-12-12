# personal_password_manager

A local password manager with a terminal interface.

```powershell
python -m pip install -r requirements.txt
python main.py
```

The app stores its encrypted vault in `passwords.vault` next to `main.py`.
`core/vault.py` handles encryption, storage, and password generation. `ui/cli.py`
handles terminal prompts and the menu.
