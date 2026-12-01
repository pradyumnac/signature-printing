# Agent Instructions

Follow these rules when you work in this repository.

## Tooling and Environment

- Use `uv` for Python package management and virtual environments. Do not use bare `pip` or `venv`.
- Keep runtime dependencies minimal. Review any new third-party package before you add it.
- Keep project specifications in `CONTEXT.md`, full user documentation in `docs/`, and a minimal intro in `README.md`.

## Code Quality and Testing

- Run `uv run ruff check .`, `uv run ruff format --check .`, and `uv run mypy src tests` before committing.
- Write smoke tests and end-to-end scenario or condition-based workflow tests in `tests/`.
- Cover both text-based and image-based PDFs.
- Run `uv run pytest` after code changes.

## Git and Branching Strategy

- Use feature branching (`feat/*`, `fix/*`, `docs/*`) off `main`.
- Do not enforce branch protection on `main` yet; enforcement starts only when the maintainer confirms **beta** status.
- Use conventional commits so `pre-commit`, CI on `main`, and `git-cliff` can validate commits and generate `CHANGELOG.md`.

## Packaging and Releases

- Build the wheel and source archive with `uv build`.
- Build the standalone Linux binary with `uv run pyinstaller --onefile --name spi --clean src/signature_printer/__main__.py`.
- Any changes after a tagged release must be built as an `rc` pre-release (for example, `0.1.4rc1`, `0.1.4rc2`, tag `v0.1.4rc2`) before cutting the next final release tag. `rc` pre-releases may be tagged, but must never be published to GitHub Releases.
