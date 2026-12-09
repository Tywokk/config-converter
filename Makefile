PYTHON ?= python3

.PHONY: run test

run:
	@$(PYTHON) src/main.py

test:
	$(PYTHON) -m pytest
