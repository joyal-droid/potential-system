.PHONY: check test validate sources sync examples examples-check package

check: test validate sources examples-check

test:
	python3 -m unittest discover -s tests

validate:
	python3 tools/validate_skills.py

sources:
	python3 tools/check_sources.py

sync:
	python3 tools/sync_shared.py

examples:
	python3 tools/build_examples.py

examples-check:
	python3 tools/build_examples.py --check

package: validate
	python3 tools/package_skills.py
