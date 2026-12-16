from pathlib import Path

from cryptography.fernet import InvalidToken
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.vault import load_vault


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle('Password Vault')
        self.resize(440, 260)

        self.vault: dict[str, dict] = {}
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(['Account', 'Username', 'Password'])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.setCentralWidget(self.table)

    def set_vault_and_populate_table(self, vault: dict[str, dict]) -> None:
        self.vault = vault
        self.table.setRowCount(len(vault))
        for row_index, (account, entry) in enumerate(sorted(vault.items())):
            self.table.setItem(row_index, 0, QTableWidgetItem(account))
            self.table.setItem(row_index, 1, QTableWidgetItem(entry['username']))

            show_button = QPushButton('Show')
            show_button.setAccessibleName(f'Show password for {account}')
            show_button.clicked.connect(
                lambda checked=False, account=account: self.show_password(account)
            )
            self.table.setCellWidget(row_index, 2, show_button)

    def show_password(self, account: str) -> None:
        password = self.vault[account].get('password')
        dialog = QDialog(self)
        dialog.setWindowTitle(f'Password for {account}')
        dialog.setMinimumWidth(320)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        layout = QVBoxLayout(dialog)

        if isinstance(password, str):
            password_view = QPlainTextEdit()
            password_view.setPlainText(password)
            password_view.setReadOnly(True)
            password_view.setMaximumHeight(90)
            layout.addWidget(password_view)
        else:
            layout.addWidget(QLabel('This entry has no saved password.'))

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.open()


class UnlockDialog(QDialog):
    def __init__(self, path: Path) -> None:
        super().__init__()
        self.path = path
        self.vault: dict[str, dict] = {}
        self.setWindowTitle('Unlock vault')
        self.setMinimumWidth(320)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        password_label = QLabel('&Master password')
        password_label.setBuddy(self.password_input)

        self.error_label = QLabel()
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        cancel_button = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_button.setAutoDefault(False)
        unlock_button = buttons.addButton('Unlock', QDialogButtonBox.ButtonRole.AcceptRole)
        unlock_button.setDefault(True)
        buttons.accepted.connect(self.try_unlock)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(password_label)
        layout.addWidget(self.password_input)
        layout.addWidget(self.error_label)
        layout.addWidget(buttons)
        self.password_input.setFocus()

    def try_unlock(self) -> None:
        password = self.password_input.text()
        if not password:
            self.show_error('Enter your master password.')
            return

        self.password_input.clear()
        try:
            vault = load_vault(self.path, password)
            for entry in vault.values():
                if not isinstance(entry, dict) or not isinstance(entry.get('username'), str):
                    raise ValueError('Unexpected vault entry format.')
        except FileNotFoundError:
            self.show_error('No vault found. Run main.py to create one in the CLI.')
        except (InvalidToken, ValueError):
            self.show_error('Unable to unlock vault. Check your password or vault file.')
        except OSError:
            self.show_error('Unable to read the vault file.')
        else:
            self.vault = vault
            self.accept()

    def show_error(self, message: str) -> None:
        self.error_label.setText(message)
        self.error_label.show()
        self.password_input.setFocus()


def main(path: Path) -> int:
    app = QApplication([])
    window = MainWindow()
    dialog = UnlockDialog(path)

    # Keep the app running while the unlock dialog gives way to the main window.
    app.setQuitOnLastWindowClosed(False)

    def show_main_window() -> None:
        window.set_vault_and_populate_table(dialog.vault)
        dialog.vault = {}
        window.show()
        app.setQuitOnLastWindowClosed(True)

    dialog.accepted.connect(show_main_window)
    dialog.rejected.connect(app.quit)
    dialog.open()
    return app.exec()


if __name__ == '__main__':
    vault_path = Path(__file__).resolve().parents[1] / 'passwords.vault'
    raise SystemExit(main(vault_path))
