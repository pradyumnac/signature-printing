# Changelog

All notable changes to this project will be documented in this file.

## [0.1.1] - 2026-12-01

### Features

- Add Click `AliasedGroup` subcommands (`impose`, `interactive`, `config`, `completion`) with command aliases (`imp`, `i`, `cfg`, `comp`).
- Add shell completion generation (`completion bash|zsh|fish`).
- Add XDG (Linux) and Roaming AppData (Windows) user config management (`config path|init|show|validate` and `--save-config`).
- Add gitignored `samples/` end-to-end bootstrap script (`scripts/bootstrap_e2e.sh`) using a Creative Commons sample PDF.

## [0.1.0] - 2026-12-01

### Features

- Impose text and image PDF pages 2-up onto A4 landscape sheets.
- Add Click CLI with TOML config loading and interactive prompt mode.
- Add wheel packaging and standalone Linux and Windows binary builds.
