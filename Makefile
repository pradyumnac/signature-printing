.PHONY: check e2e build package install changelog release clean clean-all

XDG_BIN_DIR := $(or $(XDG_BIN_HOME),$(HOME)/.local/bin)
VERSION := $(shell uv run --no-sync python -c "import signature_printer; print(signature_printer.__version__)")
ARCH := $(shell uname -m)
OS := $(shell uname -s | tr '[:upper:]' '[:lower:]')
ARCHIVE := dist/spi-v$(VERSION)-$(OS)-$(ARCH).zip

check:
	mkdir -p build
	uv run --no-sync ruff check .
	uv run --no-sync ruff format --check .
	uv run --no-sync mypy src tests
	uv run --no-sync pytest --cov --cov-fail-under=90 --cov-report=term-missing --cov-report=json:build/coverage.json -v
	uv run --no-sync python scripts/update_coverage_badge.py build/coverage.json

e2e:
	./scripts/bootstrap_e2e.sh

build:
	uv build
	uv run --no-sync pyinstaller --onefile --name spi --clean src/signature_printer/__main__.py

package: build
	rm -rf build/pkg "$(ARCHIVE)"
	mkdir -p build/pkg
	cp dist/spi LICENSE README.md build/pkg/
	cd build/pkg && uv run --no-sync python -m zipfile -c "../../$(ARCHIVE)" spi LICENSE README.md

changelog:
	uv run --no-sync python scripts/release_notes.py --version "v$(VERSION)" --output CHANGELOG.md

release: package changelog
	@if echo "$(VERSION)" | grep -q 'rc'; then echo "Refusing to publish rc pre-release v$(VERSION) to GitHub Releases."; exit 1; fi
	uv run --no-sync python scripts/release_notes.py --version "v$(VERSION)" --strip-header --output build/RELEASE_NOTES.md
	gh release create "v$(VERSION)" dist/signature_printer-$(VERSION)-py3-none-any.whl dist/signature_printer-$(VERSION).tar.gz "$(ARCHIVE)" --title "v$(VERSION)" --notes-file build/RELEASE_NOTES.md

install: build
	install -d "$(XDG_BIN_DIR)"
	install -m 0755 dist/spi "$(XDG_BIN_DIR)/spi"
	"$(XDG_BIN_DIR)/spi" --version
	"$(XDG_BIN_DIR)/spi" cfg path

clean:
	rm -rf build dist *.spec .pytest_cache .mypy_cache .ruff_cache

clean-all: clean
	rm -rf samples
