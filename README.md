# signature-printer

Print your own books at home.

`signature-printer` arranges PDF pages 2-up onto A4 landscape sheets for folded signature bookbinding. It supports text-based and image-based PDFs, creep compensation, bleed, running titles, page numbers, and blank page insertion.

## Quick start

Install the wheel with `pip` or `uv`, or download the standalone Linux or Windows binary from the Releases page:

```bash
uv tool install signature-printer
```

Impose a PDF with default settings:

```bash
signature-printer book.pdf
```

Or use interactive prompt mode:

```bash
signature-printer -i
```

## Documentation

Read the full documentation in [docs/](docs/index.md):

- [Printing Concepts](docs/printing-concepts.md)
- [Installation](docs/installation.md)
- [CLI Reference](docs/cli-reference.md)
- [TOML Configuration](docs/toml-configuration.md)
- [Workflows](docs/workflows.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Development](docs/development.md)

## License

MIT. See [LICENSE](LICENSE).
