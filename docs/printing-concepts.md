# Printing Concepts

This page explains the bookbinding concepts that `signature-printer` uses.

## Sheets and signatures

A **sheet** is one physical piece of A4 landscape paper (297 x 210 mm). Each sheet holds 4 A5 pages (148.5 x 210 mm): two on the front and two on the back.

A **signature** (also called a gathering or section) is a stack of sheets folded together at the center. If a signature uses 8 sheets, it holds `8 * 4 = 32` A5 pages.

## Imposition order

You cannot print pages 1, 2, 3, 4 in linear order when you fold a stack of sheets. The tool places pages so they read in sequence after folding:

- Outer sheet front: last page on the left, page 1 on the right.
- Outer sheet back: page 2 on the left, second-to-last page on the right.
- Inner sheets step inward toward the center spread.

The output PDF places **all sheet fronts** in the first half and **all sheet backs** in the second half. This supports manual two-pass printing and short-edge duplex printing.

## Padding

A book whose page count is not a multiple of `sheets_per_signature * 4` leaves empty slots in the final signature.

- `end_of_book` (default): Pads the end of the book with blank slots so the final signature is complete.
- `none`: Leaves trailing slots empty without extra padding logic.

## Binding fold modes

- `center_fold` (default): Standard A4 landscape sheet folded vertically down the center into two A5 halves.
- `short_edge_fold`: Shifts creep vertically when the signature folds along the shorter orientation.

## Creep compensation

When you fold multiple sheets inside one signature, inner sheets protrude farther at the fore-edge than outer sheets. After trimming the fore-edge, inner margins look narrower unless you compensate for creep.

- `creep_enabled`: Enables or disables horizontal (or vertical in `short_edge_fold`) shift per sheet.
- `creep_per_sheet_mm`: Distance in millimeters to step across sheets in one signature.
- `creep_direction`:
  - `inward` (default): Shifts inner sheets toward the spine fold.
  - `outward`: Shifts inner sheets toward the fore-edge.

## Bleed and margins

- `bleed_mm`: Extra bleed allowance around each A5 slot (in mm).
- `bleed_mode`:
  - `safe_inset` (default): Scales content inside `SLOT - 2 * bleed_mm` so nothing clips.
  - `full_bleed`: Scales content to fill `SLOT + 2 * bleed_mm` so artwork reaches the edge.
- `inner_margin_mm` and `outer_margin_mm`: Safe bounds for the running title, divider rule, and page numbers.
