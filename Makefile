.PHONY: ingest prepare validate train gate test pipeline lint register-model promote-staging promote-production rollback-production serve serve-stop monitor-up monitor-down build smoke openapi rollback

venv-python=.venv/bin/python
GIT_COMMIT=$(shell git rev-parse --short=12 HEAD)
MLFLOW_MODEL_ALIAS?=production
MODEL_VERSION=$(shell MLFLOW_MODEL_ALIAS=$(MLFLOW_MODEL_ALIAS) .venv/bin/python -c "from src.serving.model_loader import load_registered_model; print(load_registered_model().version)")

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
	$(MAKE) register-model

lint:
	$(venv-python) -m ruff check src tests scripts

compile:
	$(venv-python) -m compileall src tests scripts

register-model:
	$(venv-python) scripts/register_model.py

promote-staging:
	$(venv-python) scripts/promote_model.py --alias staging

promote-production:
	$(venv-python) scripts/smoke_api.py --expected-alias staging
	$(venv-python) scripts/promote_model.py --alias production --smoke-passed
	GIT_COMMIT=$(GIT_COMMIT) MODEL_VERSION=$(shell MLFLOW_MODEL_ALIAS=candidate .venv/bin/python -c "from src.serving.model_loader import load_registered_model; print(load_registered_model().version)") MLFLOW_MODEL_ALIAS=production docker compose up -d --wait --force-recreate api
	$(venv-python) scripts/smoke_api.py --expected-alias production

rollback-production:
	@test -n "$(ROLLBACK_VERSION)" || (echo "Set ROLLBACK_VERSION to an existing earlier ACCEPT model version" >&2; exit 2)
	$(venv-python) scripts/promote_model.py --alias staging --version "$(ROLLBACK_VERSION)"
	GIT_COMMIT=$(GIT_COMMIT) MODEL_VERSION=$(ROLLBACK_VERSION) MLFLOW_MODEL_ALIAS=staging docker compose up -d --wait --force-recreate api
	$(venv-python) scripts/smoke_api.py --expected-alias staging
	$(venv-python) scripts/promote_model.py --alias production --version "$(ROLLBACK_VERSION)" --smoke-passed
	GIT_COMMIT=$(GIT_COMMIT) MODEL_VERSION=$(ROLLBACK_VERSION) MLFLOW_MODEL_ALIAS=production docker compose up -d --wait --force-recreate api
	$(venv-python) scripts/smoke_api.py --expected-alias production

build:
	GIT_COMMIT=$(GIT_COMMIT) MODEL_VERSION=$(MODEL_VERSION) docker compose build api

serve:
	mkdir -p logs
	chmod a+rwx logs || (echo "Impossible de modifier les droits de logs/ : lance sudo chmod a+rwx logs" && exit 1)
	GIT_COMMIT=$(GIT_COMMIT) MODEL_VERSION=$(MODEL_VERSION) docker compose up -d --build --wait mlflow api

serve-stop:
	docker compose down

monitor-up:
	mkdir -p logs
	chmod a+rwx logs || (echo "Impossible de modifier les droits de logs/ : lance sudo chmod a+rwx logs" && exit 1)
	docker compose up -d prometheus grafana

monitor-down:
	docker compose stop prometheus grafana

smoke:
	$(venv-python) scripts/smoke_api.py

openapi:
	$(venv-python) scripts/export_openapi.py
rollback: rollback-production
demo-reject:
	bash scripts/demo_reject.sh
