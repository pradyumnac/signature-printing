# Project Context: signature-printer

`signature-printer` is an MIT-licensed public CLI tool. It imposes text-based and image-based PDF pages 2-up onto A4 landscape sheets for signature bookbinding.

## Core Requirements

1. Input and output: Read a source PDF (text, raster images, or mixed) and write an imposed A4 landscape PDF.
2. Signature layout: Group sheets into signatures, pad incomplete signatures, and order fronts then backs for short-edge duplex printing.
3. Print geometry: Support center-fold and short-edge-fold modes, creep compensation, bleed modes, and inner/outer margins.
4. Page overlays: Render optional running title, page numbers, and short divider rule.
5. Blank page insertion: Insert blank pages before any 1-based source page or after the last page.
6. Configuration: Dispatch settings through Click CLI flags, an optional TOML file, or an interactive prompt mode (`--interactive`).
7. Packaging and distribution:
   - Manage dependencies and the local `.venv` with `uv`.
   - Build a pip-compatible `.whl` package with `uv_build`.
   - Build standalone Linux and Windows binaries with PyInstaller.
   - Publish releases and changelogs on GitHub with `git-cliff` and GitHub Actions.

## Architecture

- `src/signature_printer/config.py`: `ImpositionConfig` dataclass, validation, and TOML loader.
- `src/signature_printer/imposer.py`: PDF imposition engine built on `pypdf` and `reportlab`.
- `src/signature_printer/cli.py`: Click CLI, flag overrides, and interactive prompt workflow.
- `src/signature_printer/__main__.py`: Module and PyInstaller entry point.

## Future Roadmap

- Evaluate `pymupdf` (`fitz`) as an alternative PDF backend to `pypdf` and `reportlab` for faster rendering and image-heavy PDFs.
- Add `spi info` / `--dry-run` preview (page count, dimensions, signature count, padded blank count).
- Evaluate optional fold/trim marks using non-printing PDF layers (OCGs) or outer bleed-zone ticks so marks never appear in the final trimmed book.
