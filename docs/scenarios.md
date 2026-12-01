# Configuration Scenarios (If This, Then That)

Use this guide to choose the right `spi` flags and TOML settings for your book.

## Quick decision matrix

| If your situation is... | Use these settings | Why |
| --- | --- | --- |
| PDF already has headers and page numbers | `spi book.pdf` | Naked mode adds no title, page numbers, or divider rule. |
| PDF has no headers or page numbers | `spi book.pdf -t "My Book" -n` | Enables running title, page numbers, and divider rule. |
| Testing the first signature of a long book | `spi book.pdf -r first:32` | Clones only the first 32 pages and writes `<stem>_first_32_imposed.pdf`. |
| Hardware duplex printer (auto two-sided) | `--duplex-order interleaved` | Orders `front 1, back 1, front 2, back 2` for single-pass duplexing. |
| Manual two-pass printer | `--duplex-order fronts_then_backs` | Prints all fronts first, then all backs after flipping the stack. |
| Thick paper or 8+ sheets per signature | `--creep --creep-mm 0.25 --creep-dir inward` | Pulls inner sheets toward the spine so fore-edge margins match after trimming. |
| Scanned pages or edge-to-edge artwork | `-b 3.0 --bleed-mode full_bleed` | Scales artwork past the A5 trim edge with no clipping gaps. |
| Start chapter 1 on a right-hand page | `--blank 1:2` | Inserts 2 blank pages before source page 1. |
| Re-running and overwriting an existing output | `-y` (`--force`) | Overwrites the existing imposed PDF without prompting. |

---

## Scenario 1: Plain book with existing page numbers

**If** your source PDF already includes its own running headers and page numbers:

**Then** run `spi` with no overlay flags:

```bash
spi book.pdf
```

By default, `show_title = false`, `show_page_numbers = false`, and no horizontal divider rule (`hr`) is drawn.

---

## Scenario 2: Adding title, page numbers, and divider rule

**If** your source PDF has clean pages with no running header or page numbers:

**Then** pass `-t` (title) and `-n` (page numbers). The divider rule (`hr`) turns on automatically when either title or page numbers are active:

```bash
spi book.pdf -t "Field Notes" -n --number-pages odd --start-page 1
```

- **If** you want the title on even pages and page numbers on odd pages:
  ```bash
  spi book.pdf -t "Field Notes" --title-pages even -n --number-pages odd
  ```
- **If** you want title or numbers **without** the divider rule:
  ```bash
  spi book.pdf -t "Field Notes" -n --no-rule
  ```
- **If** you want blank padded pages at the end to also carry numbers:
  ```bash
  spi book.pdf -n --number-blanks
  ```

---

## Scenario 3: Printing a subset or test signature

**If** you have a 250-page book and want to test print one signature before printing the whole book:

**Then** use `-r` (`--pages`) with `first:N`, `last:N`, ranges, or a mixture:

```bash
spi big_book.pdf -r first:32
```

- **If** you want pages 1–4, page 10, and the last 2 pages:
  ```bash
  spi big_book.pdf -r "1-4,10,last:2"
  ```
- **If** you want from page 120 to the end:
  ```bash
  spi big_book.pdf -r "120-"
  ```

Default output naming includes the range (`big_book_first_32_imposed.pdf` in the current working directory) so it does not overwrite a full-book imposition.

---

## Scenario 4: Hardware duplex vs. manual two-pass printing

**If** your printer supports automatic duplexing and prints front+back per sheet in one pass:

**Then** use `interleaved`:

```bash
spi book.pdf --duplex-order interleaved
```

**If** you print all fronts in one batch, flip the stack along the short edge, and feed it back for backs:

**Then** keep the default `fronts_then_backs`:

```bash
spi book.pdf --duplex-order fronts_then_backs
```

In both cases, set your printer dialog to **Flip on Short Edge** for A4 landscape sheets.

---

## Scenario 5: Thick paper and creep compensation

**If** you use heavy paper (90–120 gsm) or large signatures (8+ sheets), inner sheets push outward at the fore-edge when folded.

**Then** keep `--creep` enabled and tune `--creep-mm`:

```bash
spi book.pdf -s 8 --creep --creep-mm 0.30 --creep-dir inward
```

- **If** you fold along the shorter orientation instead of standard vertical center fold:
  ```bash
  spi book.pdf -f short-edge --creep-mm 0.25
  ```
- **If** you print a thin booklet (1–3 sheets) on standard 80 gsm paper and want exact centering:
  ```bash
  spi book.pdf -s 3 --no-creep
  ```

---

## Scenario 6: Scanned or image-based full-bleed PDFs

**If** your PDF contains full-bleed illustrations or scanned pages where white borders would show after trimming:

**Then** set bleed > 0 and `--bleed-mode full_bleed`:

```bash
spi artbook.pdf -b 3.0 --bleed-mode full_bleed
```

**If** your PDF has content close to the edge and you want a safety margin instead of edge bleed:

**Then** use `safe_inset`:

```bash
spi text_book.pdf -b 2.0 --bleed-mode safe_inset
```

---

## Option dependencies and invalid combinations

`spi` validates dependent and mutually exclusive options up front so invalid combinations fail immediately:

| Rule | Invalid example | Fix |
| --- | --- | --- |
| `full_bleed` needs `bleed_mm > 0` | `--bleed-mode full_bleed` (with bleed `0`) | Add `-b 3.0` |
| `--rule` needs title or numbers | `spi book.pdf --rule` | Add `-t "Title"` or `-n` |
| `--no-creep` excludes creep options | `--no-creep --creep-mm 0.2` | Remove `--no-creep` or `--creep-mm` |
| `--no-title` excludes title options | `--no-title -t "Book"` | Remove `--no-title` or `-t` |
| `--no-numbers` excludes number options | `--no-numbers --start-page 2` | Remove `--no-numbers` or `--start-page` |
| `--no-rule` excludes rule options | `--no-rule --rule-width 15` | Remove `--no-rule` or `--rule-width` |
| `--number-blanks` needs numbers + padding | `-p none --number-blanks` | Use `-p end_of_book -n --number-blanks` |
