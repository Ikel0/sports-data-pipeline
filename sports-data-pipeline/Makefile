.PHONY: help build up down logs clean test

help:
	@echo "Available commands:"
	@echo "  make build    - Build Docker images"
	@echo "  make up       - Start all services"
	@echo "  make down     - Stop all services"
	@echo "  make logs     - View logs"
	@echo "  make clean    - Clean temporary files"
	@echo "  make test     - Run tests"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Services started:"
	@echo "  Airflow: http://localhost:8080"
	@echo "  Streamlit: http://localhost:8501"

down:
	docker-compose down

logs:
	docker-compose logs -f

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.log" -delete
	rm -rf logs/
	rm -rf data/

test:
	pytest tests/ -v --cov=src

install:
	pip install -r requirements.txt

run-streamlit:
	streamlit run src/dashboard/streamlit_app.py

run-airflow:
	docker-compose up airflow-webserver airflow-scheduler