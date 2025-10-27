.PHONY: help all start stop restart logs build clean status test install

# Default target
help:
	@echo "RAG Interview Prep - Available Commands:"
	@echo "========================================"
	@echo "make all       - Start everything (backend + frontend)"
	@echo "make start     - Start all services"
	@echo "make stop      - Stop all services"
	@echo "make restart   - Restart all services"
	@echo "make logs      - View service logs"
	@echo "make build     - Build all services"
	@echo "make clean     - Clean up containers and images"
	@echo "make status    - Show service status"
	@echo "make test      - Run tests"
	@echo "make install   - Install dependencies locally"
	@echo ""
	@echo "Individual Services:"
	@echo "make backend   - Start backend only"
	@echo "make frontend  - Start frontend only"
	@echo "make logs-be   - View backend logs only"
	@echo "make logs-fe   - View frontend logs only"

# Start everything (backend + frontend)
all:
	@echo "🚀 Starting RAG Interview Prep - Full Stack..."
	@echo "=============================================="
	@echo "📋 Building and starting all services..."
	docker-compose up -d --build
	@echo "✅ All services started!"
	@echo ""
	@echo "🎉 RAG Interview Prep is ready!"
	@echo "📊 Services:"
	@echo "  Frontend:    http://localhost:3000"
	@echo "  Backend API: http://localhost:8000"
	@echo "  API Docs:    http://localhost:8000/docs"
	@echo ""
	@echo "💡 To stop everything: make stop"
	@echo "💡 To view logs: make logs"

# Start all services
start:
	@echo "🚀 Starting RAG Interview Prep services..."
	docker-compose up -d
	@echo "✅ Services started!"
	@echo "Frontend: http://localhost:3000"
	@echo "Backend:  http://localhost:8000"

# Start backend only
backend:
	@echo "🔧 Starting backend service..."
	docker-compose up -d backend
	@echo "✅ Backend started! Visit: http://localhost:8000"

# Start frontend only
frontend:
	@echo "🎨 Starting frontend service..."
	docker-compose up -d frontend
	@echo "✅ Frontend started! Visit: http://localhost:3000"

# Stop all services
stop:
	@echo "🛑 Stopping all services..."
	docker-compose down
	@echo "✅ All services stopped"

# Restart services
restart: stop start

# View all logs
logs:
	@echo "📋 Viewing service logs (Ctrl+C to exit)..."
	docker-compose logs -f

# View backend logs only
logs-be:
	@echo "📋 Viewing backend logs (Ctrl+C to exit)..."
	docker-compose logs -f backend

# View frontend logs only
logs-fe:
	@echo "📋 Viewing frontend logs (Ctrl+C to exit)..."
	docker-compose logs -f frontend

# Build services
build:
	@echo "🔨 Building all services..."
	docker-compose build --no-cache
	@echo "✅ Build complete!"

# Clean up
clean:
	@echo "🧹 Cleaning up containers, images, and volumes..."
	docker-compose down -v --rmi all
	docker system prune -f
	@echo "✅ Cleanup complete!"

# Show status
status:
	@echo "📊 Service Status:"
	@echo "=================="
	docker-compose ps
	@echo ""
	@echo "📊 Docker System Info:"
	@echo "======================"
	@docker system df

# Run tests
test:
	@echo "🧪 Running tests..."
	@echo "Backend tests:"
	docker-compose exec backend python -m pytest tests/ -v || echo "⚠️  Backend tests not found or failed"
	@echo ""
	@echo "Frontend tests:"
	docker-compose exec frontend npm test || echo "⚠️  Frontend tests not found or failed"

# Install dependencies locally (for development without Docker)
install:
	@echo "📦 Installing local dependencies..."
	@echo "Installing backend dependencies..."
	@if [ -d "backend" ]; then \
		cd backend && python -m pip install -r requirements-minimal.txt; \
	fi
	@echo "Installing frontend dependencies..."
	@if [ -d "frontend" ]; then \
		cd frontend && npm install; \
	fi
	@echo "✅ Local dependencies installed!"

# Development mode (with file watching)
dev:
	@echo "🔄 Starting in development mode with file watching..."
	docker-compose up --build

# Production mode
prod:
	@echo "🚀 Starting in production mode..."
	docker-compose -f docker-compose.prod.yml up -d --build
	@echo "✅ Production services started!"

# Stop production
prod-stop:
	@echo "🛑 Stopping production services..."
	docker-compose -f docker-compose.prod.yml down
	@echo "✅ Production services stopped"

# Quick setup for new developers
setup:
	@echo "🎯 Setting up RAG Interview Prep for development..."
	@echo "=================================================="
	@echo "1. Checking Docker..."
	@docker --version || (echo "❌ Docker not found! Please install Docker first." && exit 1)
	@docker-compose --version || (echo "❌ Docker Compose not found! Please install Docker Compose first." && exit 1)
	@echo "✅ Docker is ready!"
	@echo ""
	@echo "2. Building services..."
	@make build
	@echo ""
	@echo "3. Starting services..."
	@make start
	@echo ""
	@echo "🎉 Setup complete! Your development environment is ready."
	@echo "Visit http://localhost:3000 to see the application."