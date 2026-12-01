# signature-printer (`spi`)

[![CI](https://github.com/pradyumnac/signature-printing/actions/workflows/ci.yml/badge.svg)](https://github.com/pradyumnac/signature-printing/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/pradyumnac/signature-printing?include_prereleases)](https://github.com/pradyumnac/signature-printing/releases)
[![Coverage](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/pradyumnac/signature-printing/main/.github/badges/coverage.json)](https://github.com/pradyumnac/signature-printing)
[![Docs](https://readthedocs.org/projects/signature-printing/badge/?version=latest)](https://signature-printing.readthedocs.io)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff/ruff)

Print your own books at home.

`signature-printer` (installed CLI: **`spi`**) arranges text-based and image-based PDF pages 2-up onto A4 landscape sheets for folded signature bookbinding.

## Highlights

- **Text & image PDFs**: Handles vector text, scanned pages, and mixed PDFs.
- **Bookbinding geometry**: Configurable signatures, creep compensation, bleed modes, and duplex front/back ordering.
- **Page overlays**: Optional running title, page numbers, divider rule, and blank page insertion.
- **Ergonomic CLI**: Short flags, command aliases, interactive `spi wizard`, shell completions, and XDG/Roaming TOML config.

## Quick start

Install the package with `uv` or `pip`, or download the `spi` binary archive for Linux or Windows from [Releases](https://github.com/pradyumnac/signature-printing/releases):

```bash
uv tool install signature-printer
```

Impose a PDF with default settings:

```bash
spi book.pdf
```

Or launch the interactive prompt wizard:

```bash
spi wizard
```

## Documentation

Read the full documentation in [docs/](docs/index.md):

- [Printing Concepts](docs/printing-concepts.md)
- [Installation](docs/installation.md)
- [CLI Reference](docs/cli-reference.md)
- [TOML Configuration](docs/toml-configuration.md)
- [Configuration Scenarios](docs/scenarios.md)
- [Workflows](docs/workflows.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Development](docs/development.md)

## License

MIT. See [LICENSE](LICENSE).
