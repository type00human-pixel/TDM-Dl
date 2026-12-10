PYTHON ?= .venv/bin/python

.PHONY: install run test check app wheel docs
install: ## Install runtime and development dependencies into .venv.
	$(PYTHON) -m pip install -r requirements-dev.txt

run: ## Run TDM Downloader.
	$(PYTHON) -m tdm_dl.gui

test: ## Run offline Python and frontend regression tests.
	QT_QPA_PLATFORM=offscreen $(PYTHON) -m pytest -q
	node tests/test_web_search.cjs
	node tests/test_web_i18n.cjs
	node tests/test_web_catalog.cjs

check: ## Check Python formatting, lint, and desktop type safety.
	.venv/bin/ruff check --no-fix tdm_dl tests
	.venv/bin/black --check tdm_dl tests
	.venv/bin/pyright --pythonpath $(PYTHON) tdm_dl/desktop tdm_dl/__init__.py tdm_dl/metadata.py

app: ## Build TDM-Dl in dist; does not publish.
	.venv/bin/pyinstaller --noconfirm --distpath dist/tdm-current --workpath build/tdm-current packaging/TDM-Dl.spec

wheel: ## Build local wheel and source distribution; does not publish.
	.venv/bin/poetry build

docs: ## Serve local documentation when docs dependencies are installed.
	.venv/bin/poetry run mkdocs serve
