.PHONY: validate test package
PYTHON ?= python3
validate:
	$(PYTHON) -m devsecops validate --full
test:
	$(PYTHON) -m unittest discover -s tests -v
package:
	$(PYTHON) -m devsecops package
