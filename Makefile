.PHONY: setup test demo generate-dashboard deploy teardown validate-terraform lint

PYTHON ?= python3
VENV ?= .venv
PIP := $(VENV)/bin/pip
PY := $(VENV)/bin/python
TF_DIR := terraform

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@mkdir -p reports dashboard
	@echo "Setup complete. Activate: source $(VENV)/bin/activate"

test:
	PYTHONPATH=src $(PY) -m pytest tests/ -v --tb=short

demo: setup
	PYTHONPATH=src $(PY) scripts/run_demo.py
	PYTHONPATH=src $(PY) scripts/generate_dashboard.py

generate-dashboard:
	PYTHONPATH=src $(PY) scripts/generate_dashboard.py

validate-terraform:
	cd $(TF_DIR) && terraform init -backend=false && terraform validate

deploy:
	@test -f $(TF_DIR)/terraform.tfvars || cp $(TF_DIR)/terraform.tfvars.example $(TF_DIR)/terraform.tfvars
	cd $(TF_DIR) && terraform init && terraform apply -auto-approve

teardown:
	cd $(TF_DIR) && terraform destroy -auto-approve

lint:
	$(VENV)/bin/python -m compileall -q src tests scripts lambda

check: lint test validate-terraform demo
	@echo "All checks passed."
