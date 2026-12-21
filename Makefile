.PHONY: setup data etl eda features train evaluate app test lint all

VENV   ?= .venv
PYTHON ?= $(VENV)/bin/python

# PySpark 3.5 needs Java 17. Override JAVA_HOME from the environment if yours lives elsewhere.
JAVA_HOME ?= $(shell brew --prefix openjdk@17 2>/dev/null)
export JAVA_HOME

setup:
	uv venv --python 3.11 $(VENV)
	uv pip install --python $(PYTHON) -r requirements.txt
	uv pip install --python $(PYTHON) -e .
	$(JAVA_HOME)/bin/java -version

data:
	$(PYTHON) -m fraud_detection.data.download

etl:
	$(PYTHON) -m fraud_detection.etl.etl_pipeline

eda:
	$(PYTHON) -m jupyter nbconvert --to notebook --execute --inplace notebooks/01_eda.ipynb

features:
	$(PYTHON) -m fraud_detection.features.build_features

train:
	$(PYTHON) -m fraud_detection.models.train

evaluate:
	$(PYTHON) -m fraud_detection.models.evaluate

app:
	$(PYTHON) -m streamlit run app/streamlit_app.py

test:
	$(PYTHON) -m pytest -q --cov=fraud_detection --cov-report=term-missing:skip-covered

lint:
	$(PYTHON) -m ruff check src tests app
	$(PYTHON) -m ruff format --check src tests app

all: data etl features train evaluate
