# Installation

Install `signature-printer` as a Python package or as a standalone binary.

## Option 1: Install with uv (recommended)

Install from a built wheel:

```bash
uv tool install signature_printer-0.1.0-py3-none-any.whl
```

Run it from any directory:

```bash
signature-printer --version
```

## Option 2: Install with pip

Install the wheel in your Python environment (Python 3.11 or newer):

```bash
pip install signature_printer-0.1.0-py3-none-any.whl
```

## Option 3: Standalone binary (Linux and Windows)

Download the binary for your platform from the GitHub Releases page:

- **Linux**: `signature-printer-linux-x86_64`
  ```bash
  chmod +x signature-printer-linux-x86_64
  sudo mv signature-printer-linux-x86_64 /usr/local/bin/signature-printer
  ```
- **Windows**: `signature-printer-windows-x86_64.exe`
  Move the `.exe` file to a folder in your `PATH` (for example, `C:\Tools\signature-printer.exe`).
