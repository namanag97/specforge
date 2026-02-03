#!/bin/bash
# Quick launcher for Web UI

echo "🚀 Starting SpecForge Web UI..."
echo ""

# Check if API key is set
if [ -z "$GLM_API_KEY" ]; then
    echo "⚠️  GLM_API_KEY not set"
    echo "Set it with: export GLM_API_KEY=your-key-here"
    echo "Or create .env file with GLM_API_KEY=your-key"
    echo ""
fi

# Check if streamlit is installed
if ! command -v streamlit &> /dev/null; then
    echo "📦 Streamlit not found. Installing..."
    pip install streamlit --user
fi

# Initialize database if needed
if [ ! -d "data" ]; then
    mkdir -p data logs output cache backups
fi

if [ ! -f "data/spec_agent.db" ]; then
    echo "🗄️  Initializing database..."
    python3 -c "from src.db import init_db; init_db()" 2>/dev/null || python -c "from src.db import init_db; init_db()"
fi

echo "🌐 Opening Web UI at http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Start Streamlit
streamlit run src/web_ui.py
