.PHONY: setup validate clean

setup:
	python3 -m venv .venv
	.venv/bin/pip install -r scripts/requirements.txt

validate:
	.venv/bin/python scripts/validate_blueprints.py

clean:
	rm -rf .venv
	find . -type d -name "__pycache__" -exec rm -rf {} +
