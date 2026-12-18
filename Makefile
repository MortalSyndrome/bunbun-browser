PYTHON ?= python3
APP := files/bunbungo.py
VERSION := $(shell sed -n 's/^version=//p' files/template | head -n1)

.PHONY: run install uninstall compile test check package clean

run:
	$(PYTHON) $(APP)

install:
	./install-user.sh

uninstall:
	./scripts/uninstall-user.sh

compile:
	$(PYTHON) -m compileall -q files tests

test:
	QT_QPA_PLATFORM=offscreen BUNBUNGO_NO_SANDBOX=1 $(PYTHON) -m unittest discover -s tests -v

check: compile
	@$(PYTHON) $(APP) --version

package:
	./scripts/build-package.sh

clean:
	rm -rf dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type f -name '*.py[co]' -delete
