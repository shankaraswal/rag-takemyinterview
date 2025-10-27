#!/bin/bash

# Docker development commands script

set -e

case "$1" in
    "start")
        echo "🚀 Starting RAG Interview Prep application..."
        docker-compose up -d
        echo "✅ Application started!"
        echo "📱 Frontend: http://localhost:3000"
        echo "🔧 Backend: http://localhost:8000"
        ;;
    "stop")
        echo "🛑 Stopping RAG Interview Prep application..."
        docker-compose down
        echo "✅ Application stopped!"
        ;;
    "restart")
        echo "🔄 Restarting RAG Interview Prep application..."
        docker-compose restart
        echo "✅ Application restarted!"
        ;;
    "logs")
        echo "📋 Showing application logs..."
        docker-compose logs -f
        ;;
    "status")
        echo "📊 Application status:"
        docker-compose ps
        ;;
    "build")
        echo "🏗️  Rebuilding application..."
        docker-compose build --no-cache
        echo "✅ Build complete!"
        ;;
    "clean")
        echo "🧹 Cleaning up Docker resources..."
        docker-compose down -v
        docker system prune -f
        echo "✅ Cleanup complete!"
        ;;
    *)
        echo "🐳 RAG Interview Prep - Docker Development Commands"
        echo ""
        echo "Usage: $0 {start|stop|restart|logs|status|build|clean}"
        echo ""
        echo "Commands:"
        echo "  start   - Start the application"
        echo "  stop    - Stop the application"
        echo "  restart - Restart the application"
        echo "  logs    - Show application logs"
        echo "  status  - Show service status"
        echo "  build   - Rebuild Docker images"
        echo "  clean   - Clean up Docker resources"
        exit 1
        ;;
esac