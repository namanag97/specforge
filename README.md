# Spec Generation Agent v2.0 - Enterprise Edition

**Built with LangChain + LangGraph** for production-grade agent orchestration.

A probe-based specification generation agent that transforms ideas into validated, implementation-ready specs using GLM/Z.AI.

## Why LangChain + LangGraph?

Instead of building agent infrastructure from scratch, we leverage battle-tested frameworks:

✅ **LangChain** provides:
- LLM abstraction (works with any OpenAI-compatible API)
- Memory management
- Prompt templates
- Retry logic & error handling
- Callbacks for logging/tracing

✅ **LangGraph** provides:
- State machine workflows
- Conditional edges (for refinement loops)
- Built-in checkpointing (resume sessions)
- Cyclical workflows
- Visualization

✅ **Enterprise features:**
- SQLite/Postgres database
- Full audit logging
- Session management & resumability
- Multi-format export (MD, PDF, JSON)
- Cost tracking
- Statistics & reporting

## Architecture

```
┌─────────────────────────────────────────────────┐
│           LangGraph State Machine               │
├─────────────────────────────────────────────────┤
│                                                 │
│  ┌──────────┐     ┌──────────┐     ┌────────┐ │
│  │Elaborate │────▶│Run Probes│────▶│Refine? │ │
│  │  Layer   │     │          │     │        │ │
│  └──────────┘     └──────────┘     └───┬────┘ │
│       ▲                                 │      │
│       │                                 ▼      │
│  ┌────┴─────┐                     ┌─────────┐ │
│  │Next Layer│◀────────────────────│ Refine  │ │
│  └────┬─────┘                     └─────────┘ │
│       │                                        │
│       ▼                                        │
│  ┌─────────┐                                  │
│  │Finalize │                                  │
│  └─────────┘                                  │
│                                               │
└───────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────┐
│         Enterprise Infrastructure               │
├─────────────────────────────────────────────────┤
│ • SQLite/Postgres Database                     │
│ • Audit Logging (all operations)              │
│ • Session Management (pause/resume)           │
│ • Cost Tracking & Metrics                     │
│ • Multi-format Export                         │
│ • LangSmith Tracing (optional)                │
└─────────────────────────────────────────────────┘
```

## Quick Start - Choose Your Interface

### 🎨 **Option 1: Web UI** (Recommended - Best UX!)

Beautiful web interface with real-time progress, no CLI needed!

```bash
# 1. Install & Start
make install
export GLM_API_KEY=your-api-key-here
make web

# Opens at http://localhost:8501
```

**Features:**
- ✨ Modern, intuitive interface
- 📊 Real-time progress tracking
- 💾 One-click downloads (MD, PDF, JSON)
- 📈 Visual statistics dashboard
- 🔄 Easy session management

See **[QUICK_START.md](QUICK_START.md)** for detailed guide!

---

### 💬 **Option 2: Conversational (Claude Code)**

Let Claude Code be your interface! Just chat naturally:

```
"Generate a spec for a marketplace for local farmers"
```

Claude will run the agent, show progress, and deliver results conversationally.

---

### ⚙️ **Option 3: CLI** (For automation)

```bash
make run IDEA="A marketplace for local farmers"

# Or direct
python -m src.cli generate --idea "Your idea here"
```

## Usage

### Generate Spec

```bash
# Basic
make run IDEA="Your idea"

# With options
python -m src.cli generate \
  --idea "A marketplace for local farmers" \
  --user "john@example.com" \
  --export-format markdown \
  --export-format pdf \
  --export-format json
```

### Resume Session

```bash
python -m src.cli generate \
  --resume abc123-def456 \
  --idea "Continue previous spec"
```

### View Sessions

```bash
# List recent sessions
python -m src.cli sessions --limit 20

# Show session details
python -m src.cli show abc123-def456
```

### Statistics

```bash
# Usage stats
python -m src.cli stats --days 30
make stats

# Audit logs
python -m src.cli audit --limit 100 --type llm_call
make audit
```

### Export

```bash
# Export to different formats
python -m src.cli export abc123-def456 --format pdf
python -m src.cli export abc123-def456 --format json
make export SESSION=abc123-def456
```

### System Commands

```bash
# Health check
python -m src.cli health
make health

# Show config
python -m src.cli config

# View logs
make logs
```

## Makefile Commands

```bash
make help          # Show all commands
make install       # Install dependencies (auto-detects venv/uv)
make setup         # Complete first-time setup
make run           # Run agent (IDEA='your idea')
make test          # Run tests
make audit         # View audit logs
make stats         # Show statistics
make export        # Export spec (SESSION=id)
make clean         # Clean caches
make reset         # Reset everything (WARNING: deletes data)
```

## Features

### 🔄 Workflow Management (LangGraph)

- **State Machine**: 4-layer workflow with conditional refinement
- **Checkpointing**: Resume sessions from any point
- **Cyclical Flows**: Automatic refinement loops
- **Visualization**: Generate workflow diagrams

### 🗄️ Data Persistence

- **Sessions**: Track all spec generation sessions
- **Layers**: Store layer outputs with versions
- **Probes**: Record all probe executions
- **Audit Logs**: Complete operation history
- **LLM Calls**: Token usage and cost tracking

### 📊 Enterprise Features

- **Audit Trail**: Every action logged with timestamps
- **Cost Tracking**: Monitor API usage and costs
- **Statistics**: Usage analytics and reporting
- **Multi-user**: User-based session tracking
- **Export**: MD, PDF, JSON formats
- **API**: REST API for integrations (optional)

### 🔍 Observability

- **LangSmith Integration**: Trace LLM calls and agent decisions
- **Structured Logging**: JSON logs for parsing
- **Metrics**: Performance and success rate tracking
- **Health Checks**: System status monitoring

## Configuration

Edit `.env` or set environment variables:

```bash
# LLM Configuration
GLM_API_KEY=your-key
GLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
GLM_MODEL=glm-4-plus
GLM_TIMEOUT=60
GLM_MAX_RETRIES=3

# Confidence Tuning
MIN_CONFIDENCE_TO_PROCEED=0.7
PROBE_PASS_BOOST=0.1
PROBE_FAIL_PENALTY=-0.2
MAX_REFINEMENTS=2

# Features
AUDIT_ENABLED=true
CACHE_ENABLED=true
RATE_LIMIT_ENABLED=true

# LangSmith (optional)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-langsmith-key
LANGCHAIN_PROJECT=spec-agent
```

## Project Structure

```
spec/
├── src/
│   ├── agent.py           # LangGraph workflow
│   ├── cli.py             # CLI interface
│   ├── config.py          # Configuration
│   ├── db.py              # Database models
│   ├── audit.py           # Audit logging
│   ├── session.py         # Session management
│   ├── layers.py          # Layer definitions
│   ├── probes.py          # Probe generation
│   ├── llm.py             # LLM wrapper (legacy)
│   ├── spec_output.py     # Spec formatting
│   ├── export.py          # Multi-format export
│   └── stats.py           # Statistics
├── data/                  # SQLite database
├── logs/                  # Application logs
├── output/                # Generated specs
├── cache/                 # LLM response cache
├── tests/                 # Test suite
├── Makefile              # Zero-setup commands
├── requirements.txt      # Dependencies
├── .env.example          # Example config
└── README.md             # This file
```

## Technology Stack

| Component | Technology |
|-----------|------------|
| **Agent Framework** | LangChain + LangGraph |
| **LLM** | GLM 4.7 / Z.AI (OpenAI-compatible) |
| **Database** | SQLAlchemy (SQLite/Postgres) |
| **CLI** | Click + Rich |
| **Export** | ReportLab (PDF), Markdown |
| **Testing** | Pytest |
| **Logging** | Structlog |
| **Tracing** | LangSmith (optional) |

## API (Optional)

Start the REST API:

```bash
make serve
# Or
python -m src.api
```

Endpoints:
- `POST /generate` - Generate new spec
- `GET /sessions` - List sessions
- `GET /sessions/{id}` - Get session details
- `POST /export` - Export spec
- `GET /stats` - Get statistics

## Development

```bash
# Install dev dependencies
pip install -r requirements.txt

# Run tests
make test
pytest tests/ -v

# Run with debug mode
export DEBUG=true
export LOG_LEVEL=DEBUG
python -m src.cli generate --idea "Test"
```

## LangSmith Integration

Track agent execution with LangSmith:

```bash
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY=your-key
export LANGCHAIN_PROJECT=spec-agent

# Now all LLM calls are traced
make run IDEA="Test"

# View traces at: https://smith.langchain.com/
```

## Comparison: v1 vs v2

| Feature | v1 (Custom) | v2 (LangChain/LangGraph) |
|---------|-------------|--------------------------|
| Agent Framework | ❌ Custom | ✅ LangGraph |
| State Management | ❌ Manual | ✅ Built-in |
| Checkpointing | ❌ None | ✅ SQLite checkpointer |
| Retry Logic | ✅ Custom | ✅ Built-in |
| Tracing | ❌ None | ✅ LangSmith |
| Memory | ❌ Manual | ✅ Built-in |
| Testing | ⚠️ Partial | ✅ Full support |
| Visualization | ❌ None | ✅ Graph export |

## Why This Approach?

**Before (Custom):**
- Reinventing agent infrastructure
- Manual state management
- No standardization
- Hard to debug
- No community support

**After (LangChain/LangGraph):**
- Battle-tested framework
- Built-in best practices
- Easy debugging with LangSmith
- Active community
- Future-proof (supports new LLMs)

## Troubleshooting

### API Key Issues

```bash
# Check if key is set
python -m src.cli config

# Test connection
python -m src.cli health
```

### Database Issues

```bash
# Reset database
make reset

# Or manually
rm -rf data/
make db-init
```

### Dependency Issues

```bash
# Reinstall everything
make clean
make install
```

## Contributing

This uses standard LangChain/LangGraph patterns. To extend:

1. **Add new tools**: Use LangChain's tool decorators
2. **Modify workflow**: Edit `src/agent.py` state graph
3. **Add layers**: Update `src/layers.py`
4. **Custom probes**: Modify `src/probes.py`

## License

MIT

## Credits

Built with:
- [LangChain](https://langchain.com/) - LLM framework
- [LangGraph](https://langchain-ai.github.io/langgraph/) - Agent workflows
- [GLM](https://open.bigmodel.cn/) / [Z.AI](https://z.ai/) - LLM provider
- [Rich](https://rich.readthedocs.io/) - Terminal UI

---

**Enterprise Edition v2.0** - Powered by LangChain + LangGraph
