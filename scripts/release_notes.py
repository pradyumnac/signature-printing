#!/usr/bin/env python3
"""Generate conventional-commit release notes using git-cliff if available, or git log fallback."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

GROUPS: tuple[tuple[str, str], ...] = (
    ("feat", "Features"),
    ("fix", "Bug Fixes"),
    ("doc", "Documentation"),
    ("perf", "Performance"),
    ("refactor", "Refactor"),
    ("test", "Testing"),
    ("chore", "Miscellaneous Tasks"),
)


def _git_commits(rev_range: str | None) -> list[str]:
    cmd = ["git", "log", "--reverse", "--pretty=format:%s"]
    if rev_range:
        cmd.append(rev_range)
    res = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _format_from_commits(version: str, commits: list[str], include_header: bool) -> str:
    grouped: dict[str, list[str]] = {label: [] for _, label in GROUPS}
    pattern = re.compile(r"^([a-z]+)(?:\(([^)]+)\))?!?:\s*(.+)$")

    for msg in commits:
        m = pattern.match(msg)
        if not m:
            continue
        ctype, scope, body = m.group(1), m.group(2), m.group(3)
        if ctype == "chore" and scope == "release" and body.startswith("prepare for"):
            continue
        for prefix, label in GROUPS:
            if ctype.startswith(prefix):
                text = body[0].upper() + body[1:] if body else body
                entry = f"- *({scope})* {text}" if scope else f"- {text}"
                grouped[label].append(entry)
                break

    lines: list[str] = []
    if include_header:
        lines.extend(
            [
                "# Changelog",
                "",
                "All notable changes to this project will be documented in this file.",
                "",
            ]
        )
    lines.append(f"## [{version.lstrip('v')}] - {date.today().isoformat()}")
    lines.append("")
    for _, label in GROUPS:
        entries = grouped[label]
        if entries:
            lines.append(f"### {label}")
            lines.append("")
            lines.extend(entries)
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate release notes from conventional commits."
    )
    parser.add_argument("--version", required=True, help="Release tag/version, e.g. v0.1.1")
    parser.add_argument("--range", dest="rev_range", default=None, help="Git revision range")
    parser.add_argument("--output", type=Path, default=None, help="Write output to file")
    parser.add_argument("--strip-header", action="store_true", help="Omit # Changelog header")
    args = parser.parse_args()

    if shutil.which("git-cliff"):
        cmd = ["git-cliff", "-c", "cliff.toml", "--tag", args.version]
        if args.strip_header:
            cmd.append("--strip=header")
        if args.rev_range:
            cmd.append(args.rev_range)
        else:
            cmd.append("--latest")
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        content = res.stdout
    else:
        commits = _git_commits(args.rev_range)
        content = _format_from_commits(args.version, commits, include_header=not args.strip_header)

    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
