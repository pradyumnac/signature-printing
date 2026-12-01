# Development

## Local setup

Use `uv` to manage the virtual environment and dependencies:

```bash
uv sync
```

Install pre-commit hooks (optional locally, enforced in CI on `main`):

```bash
pre-commit install
pre-commit install --hook-type commit-msg
```

## Code quality checks

Run linting, formatting, type checking, and tests:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest
```

## Branching strategy

- Use **feature branching**: create `feat/<name>`, `fix/<name>`, or `docs/<name>` branches off `main`.
- Use **Conventional Commits** (`feat:`, `fix:`, `docs:`, `chore:`, `test:`, `refactor:`).
- Direct commits to `main` are currently unblocked while the project is pre-beta. Branch protection enforcement will be enabled once the project reaches **beta** status.

## Building packages and binaries

Build the wheel and source archive in `dist/`:

```bash
uv build
```

Build the standalone Linux binary in `dist/signature-printer`:

```bash
uv run pyinstaller --onefile --name signature-printer --clean src/signature_printer/__main__.py
```

## Releases and changelog

Update `CHANGELOG.md` with `git-cliff`:

```bash
git cliff -o CHANGELOG.md
```

Tagging `v*` triggers `.github/workflows/release.yml`, which builds the wheel, Linux binary, and Windows `.exe` binary and publishes a GitHub Release with `git-cliff` notes.
