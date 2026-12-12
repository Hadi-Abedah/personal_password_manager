from pathlib import Path

from ui import cli


def main() -> None:
    vault_path = Path(__file__).resolve().with_name('passwords.vault')
    cli.main(vault_path)


if __name__ == '__main__':
    main()
