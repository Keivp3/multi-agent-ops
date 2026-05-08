.PHONY: help install dev test build clean docker-up docker-down

help:
	@echo "Multi-Agent Ops System"
	@echo ""
	@echo "Usage:"
	@echo "  make install        Install backend and frontend dependencies"
	@echo "  make dev            Start backend and frontend dev servers"
	@echo "  make test           Run all tests"
	@echo "  make build          Build frontend for production"
	@echo "  make docker-up      Start all services with Docker Compose"
	@echo "  make docker-down    Stop all Docker Compose services"
	@echo "  make lint           Run linting"
	@echo "  make clean          Clean temporary files"

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

dev:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
	cd frontend && npm run dev &

test:
	cd backend && python -m pytest tests/ -v
	cd frontend && npm test -- --watch=false

build:
	cd frontend && npm run build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

lint:
	cd backend && pip install flake8 && flake8 app/
	cd frontend && npm run lint

clean:
	rm -rf backend/__pycache__
	rm -rf backend/app/__pycache__
	rm -rf backend/.pytest_cache
	rm -rf frontend/dist
	rm -rf frontend/node_modules
	rm -rf data/
