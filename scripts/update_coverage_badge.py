#!/usr/bin/env python3
"""Update .github/badges/coverage.json from pytest-cov JSON report."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main() -> int:
    cov_json = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("build/coverage.json")
    badge_path = Path(".github/badges/coverage.json")

    data = json.loads(cov_json.read_text(encoding="utf-8"))
    pct = float(data["totals"]["percent_covered"])
    color = "brightgreen" if pct >= 85 else ("green" if pct >= 80 else "yellow")

    badge = {
        "schemaVersion": 1,
        "label": "coverage",
        "message": f"{pct:.1f}%",
        "color": color,
    }
    badge_path.parent.mkdir(parents=True, exist_ok=True)
    badge_path.write_text(json.dumps(badge, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
