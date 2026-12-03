.PHONY: ingest prepare validate train gate test pipeline

venv-python=.venv/bin/python

ingest:
	$(venv-python) src/data/ingest.py

prepare:
	$(venv-python) src/data/prepare.py

validate:
	$(venv-python) src/data/validate.py

train:
	$(venv-python) src/training/train.py --repeat 2

gate:
	$(venv-python) src/gate/quality_gate.py

test:
	$(venv-python) -m pytest --cov=src --cov-report=term-missing --cov-report=html -q

pipeline:
	$(MAKE) ingest
	$(MAKE) prepare
	$(MAKE) validate
	$(MAKE) train
	$(MAKE) gate