.PHONY: build start stop restart logs status health clean

build:
	@echo "Building Docker images..."
	docker-compose build

start: build
	@echo "Starting services..."
	docker-compose up -d
	@echo "Waiting for services to be ready..."
	@sleep 5
	@curl -f http://localhost:8000/health && echo " - Backend is healthy" || echo " - Backend health check failed"
	@echo ""
	@echo "======================================"
	@echo "  My AI Partner is running!"
	@echo "  Frontend: http://localhost"
	@echo "  Backend:  http://localhost:8000"
	@echo "  API Docs: http://localhost:8000/api/docs"
	@echo "======================================"

stop:
	@echo "Stopping services..."
	docker-compose down

restart: stop start

logs:
	docker-compose logs -f

status:
	docker-compose ps

health:
	@echo "Checking backend health..."
	@curl -s http://localhost:8000/health && echo " - OK" || echo " - FAILED"
	@echo "Checking frontend..."
	@curl -s -o /dev/null -w "HTTP Status: %{http_code}\n" http://localhost

clean:
	@echo "Cleaning up containers and volumes..."
	docker-compose down -v
	@echo "Done."

prod:
	@echo "Deploying to production..."
	OPENAI_API_KEY=$(OPENAI_API_KEY) docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
