# signature-printer

`signature-printer` prepares PDF files for physical bookbinding. It takes a single-page PDF and arranges pages 2-up onto A4 landscape sheets grouped into signatures.

## Features

- Supports text-based, image-based, and mixed PDFs.
- Groups pages into configurable signatures (default: 8 sheets, 32 pages per signature).
- Orders all sheet fronts first and all sheet backs second for short-edge duplex printing.
- Applies optional creep compensation for thick paper or large signatures.
- Supports safe-inset and full-bleed scaling.
- Adds optional running titles, page numbers, and a short divider rule.
- Inserts blank pages before any source page or at the end of the book.
- Runs with CLI flags, a TOML file, or interactive prompts (`-i`).

## Next steps

- Learn how signatures work in [Printing Concepts](printing-concepts.md).
- Install the tool with [Installation](installation.md).
- Choose settings by use case in [Configuration Scenarios](scenarios.md).
- Configure options with [CLI Reference](cli-reference.md) or [TOML Configuration](toml-configuration.md).
