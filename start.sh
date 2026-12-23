#!/bin/bash
# start.sh - Quick start script for local development

set -e

echo "🏠 Pune Real Estate App - Local Setup"
echo "======================================"
echo ""

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js not found. Please install Node.js 18+"
    exit 1
fi

echo "✅ Node.js $(node -v)"
echo ""

# Check Docker
if command -v docker &> /dev/null; then
    echo "✅ Docker $(docker --version)"
    echo ""
    
    # Offer Docker option
    echo "Start with Docker? (y/n)"
    read -r docker_choice
    
    if [[ $docker_choice == "y" ]]; then
        echo "Starting services with Docker Compose..."
        docker-compose up -d
        echo ""
        echo "⏳ Waiting for services to start..."
        sleep 5
        echo ""
        echo "🚀 Services started!"
        echo "   Frontend: http://localhost:3000"
        echo "   API: http://localhost:3001"
        echo "   Database: localhost:5432"
        echo ""
        echo "Run migrations:"
        echo "   docker-compose exec api npm run db:migrate"
        exit 0
    fi
fi

echo "Starting local development without Docker..."
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
npm install

echo ""
echo "🗄️  Setting up database..."
echo "   Make sure PostgreSQL is running on localhost:5432"
echo ""
echo "   Update packages/db/.env with your database URL:"
echo "   DATABASE_URL=postgresql://user:password@localhost:5432/pune_real_estate"
echo ""

# Check database
echo "⏳ Waiting for database..."
npm run db:migrate --workspace=packages/db || {
    echo "❌ Database migration failed. Check your database connection."
    exit 1
}

echo "✅ Database ready"
echo ""

# Setup environment files
echo "⚙️  Setting up environment files..."
[ ! -f apps/api/.env ] && cp apps/api/.env.example apps/api/.env
[ ! -f apps/web/.env.local ] && touch apps/web/.env.local

echo ""
echo "🚀 Starting development servers..."
echo "   Frontend: http://localhost:3000"
echo "   API: http://localhost:3001"
echo "   Database: localhost:5432"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start both servers
npm run dev

