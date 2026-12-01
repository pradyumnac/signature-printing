# CLI Reference

`signature-printer` uses Click with subcommands, command aliases, interactive prompts, and shell completions.

## Subcommands and aliases

| Command | Aliases | Description |
| --- | --- | --- |
| `impose` | `imp`, `do` | Impose a PDF onto A4 landscape sheets. Passing a `.pdf` path directly also dispatches to `impose`. |
| `wizard` | `w`, `interactive`, `i` | Launch the interactive prompt wizard with a cross-platform terminal PDF file picker. |
| `config` | `cfg` | Manage user configuration (`path`, `init`, `show`, `edit`, `validate`). |
| `doctor` | `doc` | Check runtime dependencies, user config validity, and log directory writability. |
| `completion` | `comp` | Generate shell completion scripts for `bash`, `zsh`, or `fish`. |

## Synopsis

```bash
signature-printer [OPTIONS] [INPUT_PDF] [OUTPUT_PDF]
signature-printer impose [OPTIONS] [INPUT_PDF] [OUTPUT_PDF]
signature-printer interactive [OPTIONS]
signature-printer config {path|init|show|validate}
signature-printer completion {bash|zsh|fish}
```

- `INPUT_PDF`: Path to the source PDF. If omitted, interactive mode starts automatically.
- `OUTPUT_PDF`: Path to the imposed PDF. Defaults to `<input_stem>_imposed.pdf` in the current working directory (truncated if needed to fit filesystem filename limits).

## Shell completions

Generate and load shell completions:

```bash
signature-printer completion bash >> ~/.bashrc
signature-printer completion zsh >> ~/.zshrc
signature-printer completion fish > ~/.config/fish/completions/signature-printer.fish
```

## General flags

| Flag | Description |
| --- | --- |
| `-c, --config PATH` | Load base settings from a TOML file. CLI flags override TOML values. |
| `-y, --force` | Overwrite an existing output PDF without prompting. |
| `--save-config` | Save resolved settings to the user XDG/Roaming `config.toml`. |
| `-i, --interactive` | Prompt interactively for paths and all imposition settings. |
| `--version` | Print the version and exit. |
| `-h, --help` | Show help and exit. |

## Signature and fold options

| Flag | Values / Type | Default |
| --- | --- | --- |
| `--sheets-per-signature` | integer >= 1 | `8` |
| `--padding-mode` | `end_of_book` \| `none` | `end_of_book` |
| `--binding-fold-mode` | `center_fold` \| `short_edge_fold` | `center_fold` |
| `--duplex-order` | `fronts_then_backs` \| `interleaved` | `fronts_then_backs` |

## Creep compensation options

| Flag | Values / Type | Default |
| --- | --- | --- |
| `--creep-enabled / --no-creep-enabled` | boolean | `--creep-enabled` |
| `--creep-per-sheet-mm` | float | `0.25` |
| `--creep-direction` | `inward` \| `outward` | `inward` |

## Bleed and margin options

| Flag | Values / Type | Default |
| --- | --- | --- |
| `--bleed-mm` | float | `0.0` |
| `--bleed-mode` | `safe_inset` \| `full_bleed` | `safe_inset` |
| `--inner-margin-mm` | float | `12.0` |
| `--outer-margin-mm` | float | `10.0` |

## Running title, page numbers, and rule options

| Flag | Values / Type | Default |
| --- | --- | --- |
| `--book-title` | text | `""` (empty; enables title when set) |
| `--show-title / --no-show-title` | boolean | `--no-show-title` |
| `--title-on-alternate-pages / --no-title-on-alternate-pages` | boolean | `--no-title-on-alternate-pages` |
| `--title-alternate-parity` | `odd` \| `even` | `odd` |
| `--show-page-numbers / --no-show-page-numbers` | boolean | `--no-show-page-numbers` |
| `--page-numbers-on-alternate / --no-page-numbers-on-alternate` | boolean | `--page-numbers-on-alternate` |
| `--page-number-parity` | `odd` \| `even` | `odd` |
| `--start-page-number` | integer | `1` |
| `--number-padded-pages / --no-number-padded-pages` | boolean | `--no-number-padded-pages` |
| `--show-short-rule / --no-show-short-rule` | boolean | `--show-short-rule` |
| `--short-rule-width-mm` | float | `20.0` |
| `--short-rule-position` | `above` \| `below` | `above` |
| `--header-footer-y-mm` | float | `8.0` |

## Selecting page ranges

Use `-r, --pages SPEC` to select specific pages, ranges, first `N`, last `N`, or a mixture:

```bash
spi book.pdf -r "1-5,8,10-,first:2,last:2"
```

## Inserting blank pages

Use `--insert-blank BEFORE:COUNT` (repeatable) to insert `COUNT` blank pages before 1-based source page `BEFORE`:

```bash
signature-printer book.pdf --insert-blank 1:2 --insert-blank 15:1
```

To insert blank pages after the last page, set `BEFORE` to `total_pages + 1`.
