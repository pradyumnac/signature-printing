# TOML Configuration

`signature-printer` stores its user configuration and structured logs in OS-standard folders:

- **Config file**:
  - **Linux**: `$XDG_CONFIG_HOME/signature-printer/config.toml` (defaults to `~/.config/signature-printer/config.toml`)
  - **Windows**: `%APPDATA%\signature-printer\config.toml` (Roaming AppData)
  - **macOS**: `~/Library/Application Support/signature-printer/config.toml`
- **Structured log file** (`spi.log`, rotating):
  - **Linux**: `$XDG_STATE_HOME/signature-printer/logs/spi.log` (defaults to `~/.local/state/signature-printer/logs/spi.log`)
  - **Windows**: `%LOCALAPPDATA%\signature-printer\logs\spi.log`
  - **macOS**: `~/Library/Logs/signature-printer/spi.log`

Initialize or inspect paths with:

```bash
spi config init
spi config path
spi config show
```

You can also pass a project-specific TOML file with `--config path/to/config.toml`. You can write keys at the top level or inside an `[imposition]` table. CLI flags override values loaded from TOML.

## Full reference

| Key | Type | Default | Description |
| --- | --- | --- | --- |
| `sheets_per_signature` | int | `8` | Sheets per signature (`1 sheet = 4 pages`). |
| `padding_mode` | string | `"end_of_book"` | `"end_of_book"` or `"none"`. |
| `binding_fold_mode` | string | `"center_fold"` | `"center_fold"` or `"short_edge_fold"`. |
| `duplex_order` | string | `"fronts_then_backs"` | `"fronts_then_backs"` or `"interleaved"`. |
| `creep_enabled` | bool | `true` | Apply creep shift across sheets in a signature. |
| `creep_per_sheet_mm` | float | `0.25` | Shift per sheet step inside a signature (mm). |
| `creep_direction` | string | `"inward"` | `"inward"` or `"outward"`. |
| `bleed_mm` | float | `0.0` | Bleed allowance in mm. |
| `bleed_mode` | string | `"safe_inset"` | `"safe_inset"` or `"full_bleed"`. |
| `inner_margin_mm` | float | `12.0` | Margin near the spine fold (mm). |
| `outer_margin_mm` | float | `10.0` | Margin on the outer edge (mm). |
| `book_title` | string | `""` | Running title text. |
| `show_title` | bool | `false` | Render the running title. |
| `title_on_alternate_pages` | bool | `false` | Show title only on odd or even pages. |
| `title_alternate_parity` | string | `"odd"` | `"odd"` or `"even"` when `title_on_alternate_pages = true`. |
| `show_page_numbers` | bool | `false` | Render page numbers. |
| `page_numbers_on_alternate` | bool | `true` | Show page numbers only on odd or even pages. |
| `page_number_parity` | string | `"odd"` | `"odd"` or `"even"` when `page_numbers_on_alternate = true`. |
| `start_page_number` | int | `1` | Display number for the first content page. |
| `number_padded_pages` | bool | `false` | Number blank padded slots. |
| `show_short_rule` | bool | `true` | Draw a short horizontal divider rule. |
| `short_rule_width_mm` | float | `20.0` | Width of the divider rule (mm). |
| `short_rule_position` | string | `"above"` | `"above"` or `"below"` header/footer text. |
| `header_footer_y_mm` | float | `8.0` | Vertical offset from bottom of the A5 slot (mm). |
| `page_ranges` | string | `""` | Comma-separated 1-based page selection (`"1-5,8,10-,first:2,last:2"`). Empty = all. |
| `extra_inserted_pages` | list | `[]` | List of `[before_1based_page, count]` pairs. |

## Example file

```toml
sheets_per_signature = 8
padding_mode = "end_of_book"
binding_fold_mode = "center_fold"

creep_enabled = true
creep_per_sheet_mm = 0.25
creep_direction = "inward"

bleed_mm = 0.0
bleed_mode = "safe_inset"
inner_margin_mm = 12.0
outer_margin_mm = 10.0

book_title = "Field Notes"
show_title = true
show_page_numbers = true
start_page_number = 1

extra_inserted_pages = [[1, 2]]
```
