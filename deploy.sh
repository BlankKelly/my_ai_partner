#!/bin/bash

set -e

echo "======================================"
echo "  My AI Partner Deployment Script"
echo "======================================"

COMMAND=${1:-start}

function start() {
    echo "[1/4] Building Docker images..."
    docker-compose build

    echo "[2/4] Stopping existing containers..."
    docker-compose down

    echo "[3/4] Starting services..."
    docker-compose up -d

    echo "[4/4] Checking health..."
    sleep 5
    curl -f http://localhost:8000/health && echo "Backend is healthy" || echo "Backend health check failed"
    echo ""
    echo "======================================"
    echo "  Deployment Complete!"
    echo "  Frontend: http://localhost"
    echo "  Backend:  http://localhost:8000"
    echo "  API Docs: http://localhost:8000/api/docs"
    echo "======================================"
}

function stop() {
    echo "Stopping services..."
    docker-compose down
    echo "Services stopped."
}

function restart() {
    stop
    start
}

function logs() {
    docker-compose logs -f
}

function status() {
    docker-compose ps
}

case $COMMAND in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    logs)
        logs
        ;;
    status)
        status
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|logs|status}"
        exit 1
        ;;
esac