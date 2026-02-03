#!/bin/bash
# SpecForge - Actually working launcher

set -e

echo "🚀 Starting SpecForge..."

# Use uv if available (you have it)
if command -v uv &> /dev/null; then
    echo "📦 Installing with uv..."
    UV_HTTP_TIMEOUT=120 uv pip install streamlit sqlalchemy alembic python-dotenv pydantic pydantic-settings click rich langchain langchain-openai langgraph openai reportlab markdown2 jinja2 structlog python-json-logger python-dateutil pytz plotly --no-cache 2>/dev/null || true
else
    echo "❌ uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Create dirs
mkdir -p data logs output cache

# Set API key if not set
if [ -z "$GLM_API_KEY" ]; then
    echo ""
    echo "⚠️  Set API key:"
    echo "export GLM_API_KEY=your-key"
    echo ""
fi

# Init DB
python3 -c "from src.db import init_db; init_db()" 2>/dev/null || true

# Start
echo "🌐 http://localhost:8501"
python3 -m streamlit run src/web_ui.py
