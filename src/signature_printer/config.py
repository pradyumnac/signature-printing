"""Configuration model, XDG/Roaming paths, and TOML loader/saver."""

from __future__ import annotations

import contextlib
import os
import sys
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Literal

import click

APP_NAME = "signature-printer"

PaddingMode = Literal["end_of_book", "none"]
BindingFoldMode = Literal["center_fold", "short_edge_fold"]
CreepDirection = Literal["inward", "outward"]
BleedMode = Literal["safe_inset", "full_bleed"]
Parity = Literal["odd", "even"]
RulePosition = Literal["above", "below"]
DuplexOrder = Literal["fronts_then_backs", "interleaved"]


def default_config_dir() -> Path:
    """Return the OS-appropriate config directory (XDG on Linux, Roaming on Windows)."""
    return Path(click.get_app_dir(APP_NAME, roaming=True))


def default_config_path() -> Path:
    """Return the default user config file path."""
    return default_config_dir() / "config.toml"


def default_log_dir() -> Path:
    """Return the OS-appropriate app log directory (XDG state on Linux, LocalAppData on Windows)."""
    if sys.platform.startswith("win"):
        base = Path(
            os.environ.get("LOCALAPPDATA")
            or os.environ.get("APPDATA")
            or click.get_app_dir(APP_NAME, roaming=False)
        )
        return base / APP_NAME / "logs" if base.name != APP_NAME else base / "logs"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / APP_NAME
    xdg_state = os.environ.get("XDG_STATE_HOME")
    state_base = Path(xdg_state) if xdg_state else Path.home() / ".local" / "state"
    return state_base / APP_NAME / "logs"


def default_log_path() -> Path:
    """Return the default structured log file path."""
    return default_log_dir() / "spi.log"


def validate_page_ranges_syntax(spec: str) -> None:
    """Validate page range syntax without needing total page count."""
    tokens = [tok.strip() for tok in spec.split(",") if tok.strip()]
    if not tokens:
        raise ValueError("page_ranges cannot be only whitespace/commas")
    for tok in tokens:
        low = tok.lower()
        if low.startswith(("first:", "last:")):
            _, raw_n = low.split(":", 1)
            if not raw_n.isdigit() or int(raw_n) < 1:
                raise ValueError(f"Invalid {low.split(':')[0]} count in page_ranges: {tok!r}")
        elif "-" in low:
            start_s, end_s = low.split("-", 1)
            if not start_s.isdigit() or int(start_s) < 1:
                raise ValueError(f"Invalid range start in page_ranges: {tok!r}")
            if end_s not in ("", "end") and (not end_s.isdigit() or int(end_s) < int(start_s)):
                raise ValueError(f"Invalid range end in page_ranges: {tok!r}")
        elif not low.isdigit() or int(low) < 1:
            raise ValueError(f"Invalid page token in page_ranges: {tok!r}")


def resolve_page_ranges(spec: str, total_pages: int) -> list[int]:
    """Resolve a page_ranges spec into 1-based page numbers for a PDF of total_pages."""
    if not spec.strip():
        return list(range(1, total_pages + 1))

    validate_page_ranges_syntax(spec)
    selected: list[int] = []
    for tok in (t.strip() for t in spec.split(",") if t.strip()):
        low = tok.lower()
        if low.startswith("first:"):
            count = min(int(low.split(":", 1)[1]), total_pages)
            selected.extend(range(1, count + 1))
        elif low.startswith("last:"):
            count = min(int(low.split(":", 1)[1]), total_pages)
            selected.extend(range(total_pages - count + 1, total_pages + 1))
        elif "-" in low:
            start_s, end_s = low.split("-", 1)
            start = int(start_s)
            end = total_pages if end_s in ("", "end") else int(end_s)
            if start > total_pages or end > total_pages:
                raise ValueError(f"Page range {tok!r} exceeds PDF page count ({total_pages}).")
            selected.extend(range(start, end + 1))
        else:
            page_num = int(low)
            if page_num > total_pages:
                raise ValueError(
                    f"Page {page_num} in page_ranges exceeds PDF page count ({total_pages})."
                )
            selected.append(page_num)
    return selected


def default_output_path(
    input_pdf: Path,
    page_ranges: str = "",
    suffix: str = "_imposed.pdf",
) -> Path:
    """Build output PDF path in the current working directory, fitting FS limits."""
    out_dir = Path.cwd()
    max_name_limit = 255
    if hasattr(os, "pathconf"):
        with contextlib.suppress(OSError, ValueError):
            max_name_limit = min(max_name_limit, int(os.pathconf(out_dir, "PC_NAME_MAX")))

    range_tag = ""
    if page_ranges.strip():
        safe_range = "".join(
            ch if (ch.isalnum() or ch in ("-", "_")) else "_" for ch in page_ranges.strip()
        ).strip("_")
        if safe_range:
            range_tag = f"_{safe_range[:32]}"

    full_suffix = f"{range_tag}{suffix}"
    stem = input_pdf.stem
    candidate = f"{stem}{full_suffix}"
    if len(candidate) <= max_name_limit and len(candidate.encode("utf-8")) <= max_name_limit:
        return out_dir / candidate

    # Keep a shorter prefix from the front of stem so `<prefix>[_<range>]_imposed.pdf` fits.
    while stem:
        candidate = f"{stem}{full_suffix}"
        if len(candidate) <= max_name_limit and len(candidate.encode("utf-8")) <= max_name_limit:
            return out_dir / candidate
        stem = stem[:-1]

    return out_dir / f"output{suffix}"


@dataclass
class ImpositionConfig:
    """Settings for 2-up signature imposition."""

    # 1. Signature & Sheet Structure
    sheets_per_signature: int = 8
    padding_mode: PaddingMode = "end_of_book"

    # 2. Binding Fold & Sewing Orientation
    binding_fold_mode: BindingFoldMode = "center_fold"
    duplex_order: DuplexOrder = "fronts_then_backs"

    # 3. Creep Compensation
    creep_enabled: bool = True
    creep_per_sheet_mm: float = 0.25
    creep_direction: CreepDirection = "inward"

    # 4. Bleed & Margins
    bleed_mm: float = 0.0
    bleed_mode: BleedMode = "safe_inset"
    inner_margin_mm: float = 12.0
    outer_margin_mm: float = 10.0

    # 5. Running Title, Page Numbers & Short Divider Line
    book_title: str = ""
    show_title: bool = False
    title_on_alternate_pages: bool = False
    title_alternate_parity: Parity = "odd"

    show_page_numbers: bool = False
    page_numbers_on_alternate: bool = True
    page_number_parity: Parity = "odd"
    start_page_number: int = 1
    number_padded_pages: bool = False

    show_short_rule: bool = True
    short_rule_width_mm: float = 20.0
    short_rule_position: RulePosition = "above"
    header_footer_y_mm: float = 8.0

    # 6. Page Selection & Extra / Inserted Pages
    # Comma-separated 1-based ranges: e.g. "1-5,8,10-,first:3,last:2" (empty = all pages)
    page_ranges: str = ""
    # List of (insert_before_1based_source_page, count)
    extra_inserted_pages: list[tuple[int, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.sheets_per_signature < 1:
            raise ValueError("sheets_per_signature must be >= 1")
        if self.padding_mode not in ("end_of_book", "none"):
            raise ValueError(f"Invalid padding_mode: {self.padding_mode}")
        if self.binding_fold_mode not in ("center_fold", "short_edge_fold"):
            raise ValueError(f"Invalid binding_fold_mode: {self.binding_fold_mode}")
        if self.duplex_order not in ("fronts_then_backs", "interleaved"):
            raise ValueError(f"Invalid duplex_order: {self.duplex_order}")
        if self.creep_per_sheet_mm < 0:
            raise ValueError("creep_per_sheet_mm must be >= 0")
        if self.creep_direction not in ("inward", "outward"):
            raise ValueError(f"Invalid creep_direction: {self.creep_direction}")
        if self.bleed_mm < 0:
            raise ValueError("bleed_mm must be >= 0")
        if self.bleed_mode not in ("safe_inset", "full_bleed"):
            raise ValueError(f"Invalid bleed_mode: {self.bleed_mode}")
        if self.bleed_mode == "full_bleed" and self.bleed_mm <= 0:
            raise ValueError("full_bleed mode requires bleed_mm > 0")
        if self.inner_margin_mm < 0 or self.outer_margin_mm < 0 or self.header_footer_y_mm < 0:
            raise ValueError("Margins and header_footer_y_mm must be >= 0")
        if self.short_rule_width_mm <= 0:
            raise ValueError("short_rule_width_mm must be > 0")
        if self.title_alternate_parity not in ("odd", "even"):
            raise ValueError(f"Invalid title_alternate_parity: {self.title_alternate_parity}")
        if self.page_number_parity not in ("odd", "even"):
            raise ValueError(f"Invalid page_number_parity: {self.page_number_parity}")
        if self.short_rule_position not in ("above", "below"):
            raise ValueError(f"Invalid short_rule_position: {self.short_rule_position}")
        if self.show_title and not self.book_title.strip():
            raise ValueError("show_title=true requires a non-empty book_title")
        if self.number_padded_pages and not self.show_page_numbers:
            raise ValueError("number_padded_pages=true requires show_page_numbers=true")
        if self.number_padded_pages and self.padding_mode == "none":
            raise ValueError("number_padded_pages=true cannot be used with padding_mode='none'")
        if self.page_ranges.strip():
            validate_page_ranges_syntax(self.page_ranges)
        for before_page, count in self.extra_inserted_pages:
            if before_page < 1 or count < 1:
                raise ValueError(
                    "extra_inserted_pages entries must be (before >= 1, count >= 1), "
                    f"got {(before_page, count)}"
                )

    @property
    def pages_per_signature(self) -> int:
        return self.sheets_per_signature * 4

    @classmethod
    def from_toml(cls, path: Path) -> ImpositionConfig:
        """Load configuration from a TOML file (flat keys or [imposition] table)."""
        with path.open("rb") as f:
            raw = tomllib.load(f)

        data = raw.get("imposition", raw)
        if not isinstance(data, dict):
            raise ValueError(f"Invalid TOML structure in {path}")

        valid_names = {f.name for f in fields(cls)}
        unknown = set(data.keys()) - valid_names
        if unknown:
            raise ValueError(f"Unknown config key(s) in {path}: {', '.join(sorted(unknown))}")

        cfg = cls()
        for key, value in data.items():
            if key == "extra_inserted_pages":
                parsed: list[tuple[int, int]] = [(int(pair[0]), int(pair[1])) for pair in value]
                setattr(cfg, key, parsed)
            else:
                setattr(cfg, key, value)
        cfg.__post_init__()
        return cfg

    def to_toml(self) -> str:
        """Serialize configuration to TOML format."""

        def _fmt_bool(val: bool) -> str:
            return "true" if val else "false"

        def _fmt_str(val: str) -> str:
            escaped = val.replace("\\", "\\\\").replace('"', '\\"')
            return f'"{escaped}"'

        inserts = ", ".join(f"[{b}, {c}]" for b, c in self.extra_inserted_pages)
        lines = [
            "# signature-printer configuration",
            "",
            f"sheets_per_signature = {self.sheets_per_signature}",
            f"padding_mode = {_fmt_str(self.padding_mode)}",
            f"binding_fold_mode = {_fmt_str(self.binding_fold_mode)}",
            f"duplex_order = {_fmt_str(self.duplex_order)}",
            "",
            f"creep_enabled = {_fmt_bool(self.creep_enabled)}",
            f"creep_per_sheet_mm = {self.creep_per_sheet_mm}",
            f"creep_direction = {_fmt_str(self.creep_direction)}",
            "",
            f"bleed_mm = {self.bleed_mm}",
            f"bleed_mode = {_fmt_str(self.bleed_mode)}",
            f"inner_margin_mm = {self.inner_margin_mm}",
            f"outer_margin_mm = {self.outer_margin_mm}",
            "",
            f"book_title = {_fmt_str(self.book_title)}",
            f"show_title = {_fmt_bool(self.show_title)}",
            f"title_on_alternate_pages = {_fmt_bool(self.title_on_alternate_pages)}",
            f"title_alternate_parity = {_fmt_str(self.title_alternate_parity)}",
            "",
            f"show_page_numbers = {_fmt_bool(self.show_page_numbers)}",
            f"page_numbers_on_alternate = {_fmt_bool(self.page_numbers_on_alternate)}",
            f"page_number_parity = {_fmt_str(self.page_number_parity)}",
            f"start_page_number = {self.start_page_number}",
            f"number_padded_pages = {_fmt_bool(self.number_padded_pages)}",
            "",
            f"show_short_rule = {_fmt_bool(self.show_short_rule)}",
            f"short_rule_width_mm = {self.short_rule_width_mm}",
            f"short_rule_position = {_fmt_str(self.short_rule_position)}",
            f"header_footer_y_mm = {self.header_footer_y_mm}",
            "",
            f'page_ranges = "{self.page_ranges}"',
            f"extra_inserted_pages = [{inserts}]",
            "",
        ]
        return "\n".join(lines)

    def save_toml(self, path: Path | None = None) -> Path:
        """Write configuration to TOML at path (or default user config path)."""
        target = path or default_config_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(self.to_toml(), encoding="utf-8")
        return target
