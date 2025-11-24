#!/bin/bash

# Quick Start Script for Persian License Plate Recognition API
# استفاده: chmod +x docker-quickstart.sh && ./docker-quickstart.sh

set -e

echo "========================================"
echo "Persian License Plate API - Docker Setup"
echo "========================================"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

echo -e "${GREEN}✓${NC} Docker found"

# Check docker-compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ docker-compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo -e "${GREEN}✓${NC} Docker Compose found"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠${NC}  Creating .env file from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo -e "${GREEN}✓${NC} .env file created"
        echo "  ⚠️  Please edit .env and set PLATE_API_KEY to a secure value!"
    fi
fi

echo ""
echo "Building Docker image..."
echo "⏳ This may take several minutes on first run..."
echo ""

# Build image
docker-compose build

echo ""
echo -e "${GREEN}✓${NC} Build complete!"
echo ""
echo "Ready to run the API. Use one of these commands:"
echo ""
echo -e "${GREEN}1. Start with docker-compose:${NC}"
echo "   docker-compose up"
echo ""
echo -e "${GREEN}2. Start in background:${NC}"
echo "   docker-compose up -d"
echo ""
echo -e "${GREEN}3. View logs:${NC}"
echo "   docker-compose logs -f"
echo ""
echo -e "${GREEN}4. Stop the API:${NC}"
echo "   docker-compose down"
echo ""
echo "========================================"
echo "API will be available at: http://localhost:8000"
echo "Health check: http://localhost:8000/health"
echo "========================================"
