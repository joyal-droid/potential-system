.PHONY: check test validate sync examples package

check: test validate

test:
	python3 -m unittest discover -s tests

validate:
	python3 tools/validate_skills.py

sync:
	python3 tools/sync_shared.py

examples:
	python3 skills/system-design/scripts/atlas.py build examples/acme-booking/docs/architecture/acme-booking/atlas/system.atlas.json
	python3 skills/system-design/scripts/atlas.py build examples/trailbook/docs/architecture/trailbook/atlas/system.atlas.json
	python3 skills/system-design/scripts/atlas.py build docs/how-it-works/atlas/system.atlas.json

package: validate
	python3 tools/package_skills.py
