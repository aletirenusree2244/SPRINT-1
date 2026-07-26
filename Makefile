# Makefile targets for Sprint 1

.PHONY: all load ratios test report dashboard api clean

all: test

load:
	python -m src.etl.runner_cli

ratios:
	python -c "print('compute ratios (stub)')"

test:
	pytest -q

report:
	python -c "print('generate report (stub)')"

dashboard:
	python -c "print('start dashboard (stub)')"

api:
	python -c "print('start api (stub)')"

clean:
	rm -rf __pycache__ .pytest_cache output/*.csv nifty100.db
