#!/bin/bash
# run-streamlit.sh - Quick start script for Streamlit app

set -e

echo "🏠 Pune Real Estate App - Streamlit Version"
echo "==========================================="
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 not found. Please install Python 3.8+"
    exit 1
fi

echo "✅ Python $(python3 --version)"
echo ""

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -r requirements.txt --quiet

echo ""
echo "🚀 Starting Streamlit app..."
echo "   Open: http://localhost:8501"
echo "   Press Ctrl+C to stop"
echo ""

# Run Streamlit
streamlit run streamlit_app.py
