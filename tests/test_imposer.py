"""Smoke and end-to-end workflow tests for signature-printer (`spi`)."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas as rl_canvas

from signature_printer.cli import _pick_input_pdf_interactive, main
from signature_printer.config import default_output_path
from signature_printer.imposer import A4_HEIGHT, A4_WIDTH


@pytest.fixture(autouse=True)
def _isolated_xdg_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg_cfg"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg_state"))


def _make_text_pdf(path: Path, num_pages: int) -> None:
    c = rl_canvas.Canvas(str(path), pagesize=(420.94, 595.28))
    for i in range(1, num_pages + 1):
        c.drawString(72, 500, f"Text page {i}")
        c.showPage()
    c.save()


def _make_image_pdf(path: Path, tmp_dir: Path, num_pages: int) -> None:
    img_path = tmp_dir / "scan.png"
    Image.new("RGB", (400, 600), color=(40, 110, 180)).save(img_path)

    c = rl_canvas.Canvas(str(path), pagesize=(420.94, 595.28))
    for _ in range(num_pages):
        c.drawImage(str(img_path), 0, 0, width=420.94, height=595.28)
        c.showPage()
    c.save()


def test_e2e_text_pdf_direct_fallback_and_overrides(tmp_path: Path) -> None:
    src = tmp_path / "text_book.pdf"
    out = tmp_path / "text_imposed.pdf"
    cfg_file = tmp_path / "book.toml"
    _make_text_pdf(src, num_pages=5)

    cfg_file.write_text(
        'sheets_per_signature = 1\nbook_title = "TOML Book"\n',
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            str(src),
            str(out),
            "-c",
            str(cfg_file),
            "-t",
            "CLI Override",
            "--no-creep",
            "--title-pages",
            "odd",
            "--number-pages",
            "all",
            "--blank",
            "1:2",
        ],
    )
    assert result.exit_code == 0, result.output

    reader = PdfReader(str(out))
    # 5 source + 2 inserted = 7 -> padded to 8 (2 signatures of 4) -> 4 A4 sheets
    assert len(reader.pages) == 4
    assert float(reader.pages[0].mediabox.width) == pytest.approx(A4_WIDTH, abs=0.5)
    assert float(reader.pages[0].mediabox.height) == pytest.approx(A4_HEIGHT, abs=0.5)


def test_e2e_image_pdf_alias_full_bleed_workflow(tmp_path: Path) -> None:
    src = tmp_path / "scanned_book.pdf"
    out = tmp_path / "scanned_imposed.pdf"
    _make_image_pdf(src, tmp_path, num_pages=4)

    runner = CliRunner()
    result = runner.invoke(
        main,
        [
            "imp",
            str(src),
            str(out),
            "-s",
            "1",
            "-b",
            "3.0",
            "--bleed-mode",
            "full_bleed",
            "-f",
            "short-edge",
            "--no-title",
            "--no-numbers",
        ],
    )
    assert result.exit_code == 0, result.output

    reader = PdfReader(str(out))
    assert len(reader.pages) == 2
    assert len(reader.pages[0].images) >= 1


def test_e2e_wizard_alias_workflow(tmp_path: Path) -> None:
    src = tmp_path / "interactive.pdf"
    out = tmp_path / "interactive_out.pdf"
    _make_text_pdf(src, num_pages=4)

    answers = (
        "\n".join(
            [
                str(src),
                str(out),
                "1",  # sheets_per_signature
                "end_of_book",  # padding_mode
                "center_fold",  # binding_fold_mode
                "n",  # creep_enabled
                "0.0",  # bleed_mm
                "12.0",  # inner_margin_mm
                "10.0",  # outer_margin_mm
                "y",  # show_title
                "Prompt Book",  # book_title
                "n",  # title_on_alternate_pages
                "y",  # show_page_numbers
                "1",  # start_page_number
                "y",  # page_numbers_on_alternate
                "odd",  # page_number_parity
                "n",  # number_padded_pages
                "y",  # show_short_rule
                "20.0",  # short_rule_width_mm
                "above",  # short_rule_position
                "",  # extra_inserted_pages
                "n",  # save to XDG config?
            ]
        )
        + "\n"
    )

    runner = CliRunner()
    result = runner.invoke(main, ["i"], input=answers)
    assert result.exit_code == 0, result.output
    assert out.is_file()
    assert len(PdfReader(str(out)).pages) == 2


def test_e2e_xdg_config_and_completion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg_cfg"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg_state"))
    runner = CliRunner()

    init_res = runner.invoke(main, ["cfg", "init"])
    assert init_res.exit_code == 0, init_res.output
    expected_cfg = tmp_path / "xdg_cfg" / "signature-printer" / "config.toml"
    assert expected_cfg.is_file()

    show_res = runner.invoke(main, ["cfg", "show"])
    assert show_res.exit_code == 0, show_res.output
    assert "sheets_per_signature = 8" in show_res.output

    val_res = runner.invoke(main, ["cfg", "validate"])
    assert val_res.exit_code == 0, val_res.output

    help_res = runner.invoke(main, ["--help"])
    assert help_res.exit_code == 0, help_res.output
    assert "Commands:" in help_res.output

    path_res = runner.invoke(main, ["cfg", "path"])
    assert path_res.exit_code == 0, path_res.output
    assert "Log file" in path_res.output

    doc_res = runner.invoke(main, ["doc"])
    assert doc_res.exit_code == 0, doc_res.output
    assert "dep/pypdf" in doc_res.output
    assert "dep/reportlab" in doc_res.output

    comp_res = runner.invoke(main, ["comp", "bash"])
    assert comp_res.exit_code == 0, comp_res.output
    assert "_SPI_COMPLETE" in comp_res.output

    src = tmp_path / "log_src.pdf"
    out = tmp_path / "log_out.pdf"
    _make_text_pdf(src, num_pages=2)
    imp_res = runner.invoke(main, [str(src), str(out), "-s", "1"])
    assert imp_res.exit_code == 0, imp_res.output

    log_file = tmp_path / "xdg_state" / "signature-printer" / "logs" / "spi.log"
    assert log_file.is_file()
    log_text = log_file.read_text(encoding="utf-8")
    assert "event=impose_start" in log_text
    assert "event=impose_complete" in log_text


def test_default_output_path_truncates_long_filenames(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run_dir = tmp_path / "run_here"
    run_dir.mkdir()
    monkeypatch.chdir(run_dir)
    src_dir = tmp_path / "elsewhere"
    src_dir.mkdir()

    normal = default_output_path(src_dir / "my_book.pdf")
    assert normal.parent == run_dir
    assert normal.name == "my_book_imposed.pdf"

    long_stem = "a" * 250
    short_out = default_output_path(src_dir / f"{long_stem}.pdf")
    assert short_out.parent == run_dir
    assert short_out.name.endswith("_imposed.pdf")
    assert short_out.name.startswith("aaaa")
    assert len(short_out.name.encode("utf-8")) <= 255

    utf8_stem = "é" * 150  # 300 UTF-8 bytes
    utf8_out = default_output_path(src_dir / f"{utf8_stem}.pdf")
    assert utf8_out.parent == run_dir
    assert utf8_out.name.endswith("_imposed.pdf")
    assert len(utf8_out.name.encode("utf-8")) <= 255


def test_tty_file_picker_selects_pdf(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    sample = tmp_path / "chosen.pdf"
    _make_text_pdf(sample, num_pages=2)
    (tmp_path / "subdir").mkdir()

    class _FakePrompt:
        def __init__(self, value: object) -> None:
            self._value = value

        def ask(self) -> object:
            return self._value

    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr(
        "signature_printer.cli.questionary.select",
        lambda *_a, **_kw: _FakePrompt(sample),
    )

    picked = _pick_input_pdf_interactive(tmp_path)
    assert picked == sample
