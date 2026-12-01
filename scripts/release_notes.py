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


def _has_working_git_cliff() -> bool:
    if not shutil.which("git-cliff"):
        return False
    res = subprocess.run(["git-cliff", "--version"], capture_output=True, text=True)
    return res.returncode == 0


def _latest_tag() -> str | None:
    res = subprocess.run(
        ["git", "describe", "--tags", "--abbrev=0"],
        capture_output=True,
        text=True,
    )
    tag = res.stdout.strip()
    return tag if res.returncode == 0 and tag else None


def _git_commits(rev_range: str | None) -> list[str]:
    cmd = ["git", "log", "--reverse", "--pretty=format:%s"]
    if rev_range:
        cmd.append(rev_range)
    res = subprocess.run(cmd, check=True, capture_output=True, text=True)
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _format_section(version: str, commits: list[str]) -> str:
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

    lines: list[str] = [f"## [{version.lstrip('v')}] - {date.today().isoformat()}", ""]
    for _, label in GROUPS:
        entries = grouped[label]
        if entries:
            lines.append(f"### {label}")
            lines.append("")
            lines.extend(entries)
            lines.append("")
    if len(lines) == 2:
        lines.extend(["- Maintenance and release updates.", ""])
    return "\n".join(lines).rstrip() + "\n"


def _update_changelog_text(existing: str, new_section: str, version: str) -> str:
    header = (
        "# Changelog\n\nAll notable changes to this project will be documented in this file.\n\n"
    )
    ver_heading = f"## [{version.lstrip('v')}]"
    if not existing.strip():
        return header + new_section
    body = existing
    if body.startswith("# Changelog"):
        parts = body.split("\n## [", 1)
        tail = "## [" + parts[1] if len(parts) == 2 else ""
    else:
        tail = body
    # Replace existing section for the same version if re-running
    if tail.startswith(ver_heading):
        rest = tail.split("\n## [", 1)
        tail = "## [" + rest[1] if len(rest) == 2 else ""
    return header + new_section + ("\n" + tail.lstrip() if tail.strip() else "")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate release notes from conventional commits."
    )
    parser.add_argument("--version", required=True, help="Release tag/version, e.g. v0.1.2")
    parser.add_argument("--range", dest="rev_range", default=None, help="Git revision range")
    parser.add_argument("--output", type=Path, default=None, help="Write output to file")
    parser.add_argument("--strip-header", action="store_true", help="Omit # Changelog header")
    args = parser.parse_args()

    if _has_working_git_cliff():
        cmd = ["git-cliff", "-c", "cliff.toml", "--tag", args.version]
        if args.strip_header:
            cmd.append("--strip=header")
        if args.rev_range:
            cmd.append(args.rev_range)
        elif args.strip_header:
            cmd.append("--unreleased")
        res = subprocess.run(cmd, check=True, capture_output=True, text=True)
        content = res.stdout
    else:
        rev_range = args.rev_range
        if rev_range is None:
            prev_tag = _latest_tag()
            if prev_tag and prev_tag != args.version:
                rev_range = f"{prev_tag}..HEAD"
        commits = _git_commits(rev_range)
        section = _format_section(args.version, commits)
        if args.strip_header:
            content = section
        else:
            existing = (
                args.output.read_text(encoding="utf-8")
                if args.output and args.output.is_file()
                else ""
            )
            content = _update_changelog_text(existing, section, args.version)

    if args.output:
        args.output.write_text(content, encoding="utf-8")
    else:
        print(content, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
