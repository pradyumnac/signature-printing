#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

SAMPLE_URL="${SAMPLE_PDF_URL:-https://commons.wikimedia.org/wiki/Special:FilePath/Editing_Wikipedia_brochure_EN.pdf}"
SAMPLES_DIR="$ROOT_DIR/samples"
SAMPLE_PDF="$SAMPLES_DIR/cc_sample.pdf"
IMPOSED_PDF="$SAMPLES_DIR/cc_sample_imposed.pdf"

echo "==> 1. Sync uv environment"
uv sync

echo "==> 2. Run ruff, mypy, and pytest with coverage"
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync mypy src tests
uv run --no-sync pytest --cov --cov-fail-under=80 -v

echo "==> 3. Build wheel and source distribution"
uv build

echo "==> 4. Fetch CC-licensed sample PDF into gitignored samples/"
mkdir -p "$SAMPLES_DIR"
if [[ ! -f "$SAMPLE_PDF" ]]; then
  curl -fsSL -A "signature-printer-e2e/0.1.1" "$SAMPLE_URL" -o "$SAMPLE_PDF"
fi

echo "==> 5. Verify spi CLI QoL commands (help, aliases, config path, completion)"
uv run --no-sync spi --version
uv run --no-sync spi cfg path
uv run --no-sync spi comp bash >/dev/null

echo "==> 6. Run end-to-end imposition on CC sample PDF"
uv run --no-sync spi imp "$SAMPLE_PDF" "$IMPOSED_PDF" -s 4 -t "CC Sample"

echo "==> 7. Verify imposed PDF output"
uv run --no-sync python - "$SAMPLE_PDF" "$IMPOSED_PDF" <<'PY'
import sys
from pypdf import PdfReader

src = PdfReader(sys.argv[1])
out = PdfReader(sys.argv[2])
assert len(src.pages) > 0, "Source PDF has no pages"
assert len(out.pages) > 0 and len(out.pages) % 2 == 0, "Imposed PDF must have even >0 pages"
w = float(out.pages[0].mediabox.width)
h = float(out.pages[0].mediabox.height)
assert abs(w - 841.89) < 1.0 and abs(h - 595.28) < 1.0, f"Unexpected page size: {w}x{h}"
print(f"Verified: {len(src.pages)} source pages -> {len(out.pages)} A4 landscape imposed pages ({w:.1f}x{h:.1f} pt)")
PY

echo "==> E2E bootstrap complete."
