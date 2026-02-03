# SpecForge 🔨

AI-powered specification generator. Turn ideas into validated specs using probe-based validation.

## Quick Start

```bash
# 1. Install
pip install -r requirements.txt --user

# 2. Set API key
export GLM_API_KEY=your-key-here

# 3. Run Web UI
streamlit run src/web_ui.py

# Or CLI
python -m src.cli generate --idea "Your idea here"
```

## Get API Key

- GLM: https://open.bigmodel.cn/
- Z.AI: https://z.ai/

## Features

- 🎨 Web UI (Streamlit)
- 🤖 LangChain + LangGraph agent
- 📊 Session management
- 💾 Export (MD, PDF, JSON)
- 📈 Cost tracking

## Tech Stack

- **Agent**: LangChain + LangGraph
- **UI**: Streamlit
- **DB**: SQLAlchemy + SQLite
- **LLM**: Any OpenAI-compatible API

## Issues?

```bash
# Reinstall
pip install -r requirements.txt --force-reinstall --user

# Check config
python -m src.cli config

# Test
python -m src.cli health
```

## License

MIT
