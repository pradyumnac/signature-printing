# Workflows

Common end-to-end workflows for printing books with `signature-printer`.

## Text-based PDF with running title

Impose a text PDF into 8-sheet signatures with a custom running title:

```bash
signature-printer novel.pdf --book-title "The Great Novel" --sheets-per-signature 8
```

## Scanned or image-based PDF with full bleed

For scanned pages or full-bleed artwork where you do not want extra header overlays:

```bash
signature-printer scan.pdf scan_imposed.pdf \
  --bleed-mm 3.0 \
  --bleed-mode full_bleed \
  --no-show-title \
  --no-show-page-numbers
```

## Insert blank endpapers before page 1

Add 2 blank pages before source page 1 so the title page starts on the right-hand side:

```bash
signature-printer book.pdf --insert-blank 1:2
```

## Interactive prompt mode

Run without arguments or pass `-i` to answer prompts step by step:

```bash
signature-printer -i
```

## Printing the imposed PDF

The output PDF places all sheet fronts in the first half (`1..N/2`) and all sheet backs in the second half (`N/2+1..N`).

- **Duplex printer**: Print pages `1..N/2` first, reload the stack without rotating it, or print duplex with **short-edge flip** enabled.
- **Manual two-pass**: Print the first half (`fronts`), flip the stack along the short edge, put it back in the tray, and print the second half (`backs`).
- Fold each signature stack in half, nest if needed, and sew along the center fold.
