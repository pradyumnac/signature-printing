.PHONY: check e2e build install clean

XDG_BIN_DIR := $(or $(XDG_BIN_HOME),$(HOME)/.local/bin)

check:
	uv run --no-sync ruff check .
	uv run --no-sync ruff format --check .
	uv run --no-sync mypy src tests
	uv run --no-sync pytest --cov --cov-fail-under=80 -v

e2e:
	./scripts/bootstrap_e2e.sh

build:
	uv build
	uv run --no-sync pyinstaller --onefile --name spi --clean src/signature_printer/__main__.py

install: build
	install -d "$(XDG_BIN_DIR)"
	install -m 0755 dist/spi "$(XDG_BIN_DIR)/spi"
	"$(XDG_BIN_DIR)/spi" --version
	"$(XDG_BIN_DIR)/spi" cfg path

clean:
	rm -rf build dist *.spec .pytest_cache .mypy_cache .ruff_cache
