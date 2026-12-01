# Troubleshooting

## Backs of sheets are upside down

Your printer used **long-edge flip** instead of **short-edge flip**. Select **Flip on Short Edge** in your printer dialog when printing A4 landscape sheets.

## Page content looks too small or leaves wide margins

Check `--bleed-mm` and `--bleed-mode`:

- `safe_inset` shrinks content slightly when `--bleed-mm > 0` so nothing clips.
- Use `--bleed-mm 0` for normal text PDFs, or `--bleed-mode full_bleed` for edge-to-edge artwork.

## Padded blank pages show page numbers

By default, `--no-number-padded-pages` is active so trailing blank slots stay unnumbered. If you passed `--number-padded-pages` in your TOML file or CLI, remove it.

## Unknown key error when loading TOML

Check your TOML file against [TOML Configuration](toml-configuration.md). `signature-printer` rejects unknown keys so typos fail early instead of being ignored.
