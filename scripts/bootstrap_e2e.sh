#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

SAMPLE_URL="${SAMPLE_PDF_URL:-https://commons.wikimedia.org/wiki/Special:FilePath/Editing_Wikipedia_brochure_EN.pdf}"
SAMPLE2_URL="${SAMPLE2_PDF_URL:-https://commons.wikimedia.org/wiki/Special:FilePath/Welcome_to_Wikipedia_brochure_EN.pdf}"
SAMPLES_DIR="$ROOT_DIR/samples"
SAMPLE_PDF="$SAMPLES_DIR/cc_sample.pdf"
SAMPLE2_PDF="$SAMPLES_DIR/cc_brochure.pdf"
IMPOSED_PDF="$SAMPLES_DIR/cc_sample_imposed.pdf"
IMPOSED2_PDF="$SAMPLES_DIR/cc_brochure_imposed.pdf"

echo "==> 1. Sync uv environment"
uv sync

echo "==> 2. Run ruff, mypy, and pytest with coverage"
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src tests
uv run --no-sync pytest --cov --cov-fail-under=90 -v

echo "==> 3. Build wheel and source distribution"
uv build

echo "==> 4. Fetch CC-licensed sample PDFs into gitignored samples/"
mkdir -p "$SAMPLES_DIR"
if [[ ! -f "$SAMPLE_PDF" ]]; then
  curl -fsSL -A "signature-printer-e2e/0.1.2" "$SAMPLE_URL" -o "$SAMPLE_PDF"
fi
if [[ ! -f "$SAMPLE2_PDF" ]]; then
  curl -fsSL -A "signature-printer-e2e/0.1.2" "$SAMPLE2_URL" -o "$SAMPLE2_PDF"
fi

echo "==> 5. Verify spi CLI QoL commands (help, aliases, config path, doctor, completion)"
uv run --no-sync spi --version
uv run --no-sync spi cfg path
uv run --no-sync spi doctor
uv run --no-sync spi comp bash >/dev/null

echo "==> 6. Run end-to-end imposition on multiple CC sample PDFs"
uv run --no-sync spi imp -y "$SAMPLE_PDF" "$IMPOSED_PDF" -s 4 -t "CC Sample"
uv run --no-sync spi imp -y "$SAMPLE2_PDF" "$IMPOSED2_PDF" -s 2 -b 3 --bleed-mode full_bleed --no-title --no-numbers

echo "==> 7. Verify imposed PDF outputs"
uv run --no-sync python - "$SAMPLE_PDF" "$IMPOSED_PDF" "$SAMPLE2_PDF" "$IMPOSED2_PDF" <<'PY'
import sys
from pypdf import PdfReader

pairs = [(sys.argv[1], sys.argv[2]), (sys.argv[3], sys.argv[4])]
for src_p, out_p in pairs:
    src = PdfReader(src_p)
    out = PdfReader(out_p)
    assert len(src.pages) > 0, f"Source PDF has no pages: {src_p}"
    assert len(out.pages) > 0 and len(out.pages) % 2 == 0, f"Imposed PDF must have even >0 pages: {out_p}"
    w = float(out.pages[0].mediabox.width)
    h = float(out.pages[0].mediabox.height)
    assert abs(w - 841.89) < 1.0 and abs(h - 595.28) < 1.0, f"Unexpected page size: {w}x{h}"
    print(f"Verified {src_p}: {len(src.pages)} source pages -> {len(out.pages)} A4 landscape imposed pages ({w:.1f}x{h:.1f} pt)")
PY

echo "==> E2E bootstrap complete."
