"""Core 2-up signature imposition logic."""

from __future__ import annotations

import logging
import math
import sys
from io import BytesIO
from pathlib import Path

import click
from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from reportlab.pdfgen import canvas as rl_canvas

from signature_printer.config import ImpositionConfig, resolve_page_ranges

logger = logging.getLogger("signature_printer.imposer")

MM_TO_PT = 72.0 / 25.4
A4_WIDTH = 297.0 * MM_TO_PT  # Landscape A4 width (~841.89 pt)
A4_HEIGHT = 210.0 * MM_TO_PT  # Landscape A4 height (~595.28 pt)
SLOT_WIDTH = A4_WIDTH / 2.0  # A5 width (~420.94 pt)
SLOT_HEIGHT = A4_HEIGHT  # A5 height (~595.28 pt)


def build_page_stream(
    pages_by_num: dict[int, PageObject],
    selected_pages: list[int],
    total_src_pages: int,
    config: ImpositionConfig,
) -> list[tuple[PageObject | None, bool]]:
    """Build ordered (src_page_or_None, is_padded_blank) entries with page ranges and insertions."""
    insert_map: dict[int, int] = {}
    for before_page_1based, extra_count in config.extra_inserted_pages:
        if extra_count > 0:
            insert_map[before_page_1based] = insert_map.get(before_page_1based, 0) + extra_count

    stream: list[tuple[PageObject | None, bool]] = []
    for page_num in selected_pages:
        if page_num in insert_map:
            for _ in range(insert_map[page_num]):
                stream.append((None, True))
        stream.append((pages_by_num[page_num], False))

    # Support insertions placed after the last page
    after_end_key = total_src_pages + 1
    if after_end_key in insert_map:
        for _ in range(insert_map[after_end_key]):
            stream.append((None, True))

    pages_per_sig = config.pages_per_signature
    if config.padding_mode == "end_of_book" and len(stream) > 0:
        remainder = len(stream) % pages_per_sig
        if remainder != 0:
            pad_needed = pages_per_sig - remainder
            for _ in range(pad_needed):
                stream.append((None, True))

    return stream


def should_show_on_page(
    display_page_num: int,
    enabled: bool,
    alternate_only: bool,
    parity: str,
) -> bool:
    if not enabled:
        return False
    if not alternate_only:
        return True
    is_odd = (display_page_num % 2) == 1
    return is_odd if parity == "odd" else not is_odd


def build_overlay_page(
    display_page_num: int | None,
    slot_index: int,
    bleed_pt: float,
    config: ImpositionConfig,
) -> PdfReader | None:
    """Render optional title, short divider rule, and page number onto an A4 sheet overlay."""
    if display_page_num is None:
        return None

    show_title = should_show_on_page(
        display_page_num,
        config.show_title,
        config.title_on_alternate_pages,
        config.title_alternate_parity,
    ) and bool(config.book_title.strip())
    show_pnum = should_show_on_page(
        display_page_num,
        config.show_page_numbers,
        config.page_numbers_on_alternate,
        config.page_number_parity,
    )
    if not show_title and not show_pnum:
        return None

    buf = BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=(A4_WIDTH, A4_HEIGHT))

    slot_x0 = slot_index * SLOT_WIDTH
    inner_pt = config.inner_margin_mm * MM_TO_PT
    outer_pt = config.outer_margin_mm * MM_TO_PT
    y_base = max(config.header_footer_y_mm * MM_TO_PT, bleed_pt + 4.0)

    if slot_index == 0:
        left_bound = slot_x0 + outer_pt
        right_bound = slot_x0 + SLOT_WIDTH - inner_pt
    else:
        left_bound = slot_x0 + inner_pt
        right_bound = slot_x0 + SLOT_WIDTH - outer_pt

    c.setFont("Helvetica", 8)

    if config.show_short_rule:
        rule_w = min(config.short_rule_width_mm * MM_TO_PT, max(10.0, right_bound - left_bound))
        rule_x = (left_bound + right_bound - rule_w) / 2.0
        rule_y = (
            (y_base + 11.0) if config.short_rule_position == "above" else max(2.0, y_base - 4.0)
        )
        c.setLineWidth(0.6)
        c.line(rule_x, rule_y, rule_x + rule_w, rule_y)

    if show_title and config.book_title:
        c.drawString(left_bound, y_base, config.book_title)

    if show_pnum:
        c.drawRightString(right_bound, y_base, str(display_page_num))

    c.showPage()
    c.save()
    buf.seek(0)
    return PdfReader(buf)


def place_in_slot(
    sheet_page: PageObject,
    src_page: PageObject | None,
    slot_index: int,
    sheet_index_in_sig: int,
    bleed_pt: float,
    config: ImpositionConfig,
) -> None:
    """Scale and position a source page in left (0) or right (1) slot with creep and bleed."""
    if src_page is None:
        return

    if src_page.rotation:
        src_page.transfer_rotation_to_content()

    src_left = float(src_page.mediabox.left)
    src_bottom = float(src_page.mediabox.bottom)
    src_w = float(src_page.mediabox.width)
    src_h = float(src_page.mediabox.height)
    if src_w <= 0 or src_h <= 0:
        return

    if config.bleed_mode == "full_bleed":
        target_w = SLOT_WIDTH + 2.0 * bleed_pt
        target_h = SLOT_HEIGHT + 2.0 * bleed_pt
        scale = max(target_w / src_w, target_h / src_h)
    else:
        avail_w = max(1.0, SLOT_WIDTH - 2.0 * bleed_pt)
        avail_h = max(1.0, SLOT_HEIGHT - 2.0 * bleed_pt)
        scale = min(avail_w / src_w, avail_h / src_h)

    scaled_w = src_w * scale
    scaled_h = src_h * scale

    slot_x0 = slot_index * SLOT_WIDTH
    x_offset = slot_x0 + (SLOT_WIDTH - scaled_w) / 2.0
    y_offset = (SLOT_HEIGHT - scaled_h) / 2.0

    if config.creep_enabled:
        mid_offset = (config.sheets_per_signature - 1) / 2.0
        creep_pt = ((config.sheets_per_signature - 1 - sheet_index_in_sig) - mid_offset) * (
            config.creep_per_sheet_mm * MM_TO_PT
        )
        toward_spine_sign = 1.0 if slot_index == 0 else -1.0
        shift_inward = config.creep_direction == "inward"
        direction_sign = toward_spine_sign if shift_inward else -toward_spine_sign

        if config.binding_fold_mode == "short_edge_fold":
            y_offset += direction_sign * creep_pt
        else:
            x_offset += direction_sign * creep_pt

    transform = (
        Transformation()
        .translate(-src_left, -src_bottom)
        .scale(scale, scale)
        .translate(x_offset, y_offset)
    )
    sheet_page.merge_transformed_page(src_page, transform)


def _render_sheet_side(
    writer: PdfWriter,
    sheet_index_in_sig: int,
    left_info: tuple[PageObject | None, int | None],
    right_info: tuple[PageObject | None, int | None],
    bleed_pt: float,
    config: ImpositionConfig,
) -> None:
    sheet = writer.add_blank_page(width=A4_WIDTH, height=A4_HEIGHT)
    place_in_slot(sheet, left_info[0], 0, sheet_index_in_sig, bleed_pt, config)
    place_in_slot(sheet, right_info[0], 1, sheet_index_in_sig, bleed_pt, config)
    left_overlay = build_overlay_page(left_info[1], 0, bleed_pt, config)
    if left_overlay is not None:
        sheet.merge_page(left_overlay.pages[0])
    right_overlay = build_overlay_page(right_info[1], 1, bleed_pt, config)
    if right_overlay is not None:
        sheet.merge_page(right_overlay.pages[0])


def impose_signature_2up(
    input_pdf: Path,
    output_pdf: Path,
    config: ImpositionConfig | None = None,
) -> int:
    """Impose input_pdf onto A4 landscape sheets and write output_pdf.

    Returns the number of output pages written.
    """
    cfg = config or ImpositionConfig()
    reader = PdfReader(str(input_pdf))
    total_src_pages = len(reader.pages)
    if total_src_pages == 0:
        raise ValueError("Input PDF has no pages.")

    selected_pages = resolve_page_ranges(cfg.page_ranges, total_src_pages)
    unique_page_nums = sorted(set(selected_pages))
    cloned = PdfWriter()
    cloned.append(reader, pages=[p - 1 for p in unique_page_nums])
    pages_by_num = {page_num: cloned.pages[idx] for idx, page_num in enumerate(unique_page_nums)}

    stream = build_page_stream(pages_by_num, selected_pages, total_src_pages, cfg)
    total_imposed_slots = len(stream)
    pages_per_sig = cfg.pages_per_signature
    num_signatures = math.ceil(total_imposed_slots / pages_per_sig)
    bleed_pt = cfg.bleed_mm * MM_TO_PT

    # Assign display page numbers sequentially across slots (optionally skipping padded blanks)
    display_numbers: list[int | None] = []
    current_num = cfg.start_page_number
    for _src_page, is_padded in stream:
        if is_padded and not cfg.number_padded_pages:
            display_numbers.append(None)
        else:
            display_numbers.append(current_num)
            current_num += 1

    def get_slot_info(imposed_pos: int) -> tuple[PageObject | None, int | None]:
        zero_idx = imposed_pos - 1
        if 0 <= zero_idx < total_imposed_slots:
            src_pg, _ = stream[zero_idx]
            return src_pg, display_numbers[zero_idx]
        return None, None

    front_sheets = []
    back_sheets = []

    for sig in range(num_signatures):
        base = sig * pages_per_sig
        for s in range(cfg.sheets_per_signature):
            front_left_pos = base + pages_per_sig - 2 * s
            front_right_pos = base + 1 + 2 * s

            back_left_pos = base + 2 + 2 * s
            back_right_pos = base + pages_per_sig - 1 - 2 * s

            front_sheets.append((s, get_slot_info(front_left_pos), get_slot_info(front_right_pos)))
            back_sheets.append((s, get_slot_info(back_left_pos), get_slot_info(back_right_pos)))

    writer = PdfWriter()
    ordered_sides = (
        [side for pair in zip(front_sheets, back_sheets, strict=True) for side in pair]
        if cfg.duplex_order == "interleaved"
        else front_sheets + back_sheets
    )

    with click.progressbar(
        ordered_sides,
        label="Imposing sheets",
        file=sys.stderr,
    ) as bar:
        for s, left_info, right_info in bar:
            _render_sheet_side(writer, s, left_info, right_info, bleed_pt, cfg)

    writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)

    output_pdf.parent.mkdir(parents=True, exist_ok=True)
    with output_pdf.open("wb") as f:
        writer.write(f)

    total_pages = len(writer.pages)
    logger.info(
        "event=impose_complete input=%s output=%s source_pages=%d imposed_slots=%d "
        "signatures=%d sheets_per_signature=%d output_pages=%d fold_mode=%s bleed_mm=%.2f",
        input_pdf,
        output_pdf,
        len(reader.pages),
        total_imposed_slots,
        num_signatures,
        cfg.sheets_per_signature,
        total_pages,
        cfg.binding_fold_mode,
        cfg.bleed_mm,
    )
    print(
        f"Imposed slots: {total_imposed_slots} across {num_signatures} "
        f"signature(s) of {cfg.sheets_per_signature} sheets"
    )
    half_pages = total_pages // 2
    print(f"Output imposed pages: {total_pages} ({half_pages} fronts + {half_pages} backs)")
    print(f"Saved to: {output_pdf}")
    return total_pages
