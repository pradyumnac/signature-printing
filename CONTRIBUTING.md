# Contributing

Contributions are welcome.

## Setup

1. Fork and clone the repository.
2. Sync the local environment with `uv`:
   ```bash
   uv sync
   ```
3. Install pre-commit hooks:
   ```bash
   pre-commit install
   pre-commit install --hook-type commit-msg
   ```

## Branching and commits

- Create a feature branch off `main` (`feat/<name>`, `fix/<name>`, or `docs/<name>`).
- Use Conventional Commits (`feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`).

## Verification

Run quality checks and end-to-end tests before you open a pull request:

```bash
make check
make e2e
```
