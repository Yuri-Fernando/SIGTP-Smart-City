.PHONY: install dev seed test import clean
install:
	python -m pip install -r backend/requirements-dev.txt
seed:
	PYTHONPATH=backend python -m sigtp.seed
dev:
	PYTHONPATH=backend python -m uvicorn sigtp.api:app --reload --host 127.0.0.1 --port 8000
test:
	python -m pytest
docker:
	docker compose up --build
clean:
	rm -rf runtime .pytest_cache
