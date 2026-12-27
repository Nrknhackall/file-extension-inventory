# file-extension-inventory

Read-only CLI that recursively groups files by lowercased extension and reports file counts and total bytes. It never opens file contents and skips symbolic links.

## Requirements

Python 3.11 or newer. No dependencies or network access.

## Usage

```powershell
python extension_inventory.py C:\work\assets
python extension_inventory.py C:\work\assets --json
python extension_inventory.py C:\work\assets --top 10
```

Files without a suffix (including dotfiles such as `.env`) are grouped as `[no extension]`. The text report sorts by total bytes descending; JSON output includes per-group `count` and `bytes`. Files are only stat'ed; symlinks are not followed. Exit code 0 indicates a complete scan, 1 indicates a partial scan with reported errors, and 2 indicates an invalid directory.

## Tests

```powershell
python -m unittest -v
```

## License

MIT. See [LICENSE](LICENSE).
