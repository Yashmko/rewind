.PHONY: setup dev run test check browser samples bench
PY=.venv/bin/python
setup:
	sh scripts/install.sh
dev:
	sh scripts/install.sh requirements-dev.txt
run:
	$(PY) app.py
test:
	$(PY) -m unittest discover -v
check: test
	.venv/bin/ruff check .
	.venv/bin/ruff format --check .
	.venv/bin/mypy *.py
	node --check static/app.js
browser:
	$(PY) browser.py
samples:
	$(PY) samples.py
bench:
	$(PY) benchmark.py

.PHONY: package-check
package-check:
	$(PY) scripts/check_package.py
	$(PY) verify.py fixtures/memories/reference.json examples/report.json examples/recovery.zip
	$(PY) replay.py fixtures/memories/reference.json examples/report.json fixtures/memories/0.zip fixtures/memories/1.zip
