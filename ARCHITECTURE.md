# Architecture Overview

## Why LangChain + LangGraph?

You were absolutely right to question building from scratch. Here's why we use existing frameworks:

### The Problem with Custom Agent Frameworks

**What we avoided:**
```python
# ❌ Custom (what we were doing)
- Manual state management
- Custom retry logic
- DIY memory management
- Reinventing checkpointing
- No standardization
- Hard to debug
- No community patterns
```

### The LangChain/LangGraph Solution

**What we get for free:**
```python
# ✅ LangChain + LangGraph
- State machine workflows
- Built-in checkpointing
- Automatic retries
- Memory management
- Tool calling
- Tracing (LangSmith)
- Community support
- Future-proof
```

## Architecture Layers

```
┌─────────────────────────────────────────┐
│    User Interface Layer                 │
│  • CLI (Click + Rich)                   │
│  • REST API (FastAPI) [optional]        │
│  • Makefile (zero-setup)                │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    Agent Orchestration Layer            │
│  • LangGraph State Machine              │
│  • LangChain LLM abstraction            │
│  • Prompt templates                     │
│  • Tool calling                         │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    Business Logic Layer                 │
│  • Spec generation workflow             │
│  • Probe-based validation               │
│  • Layer elaboration                    │
│  • Refinement loops                     │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    Data Persistence Layer               │
│  • SQLAlchemy ORM                       │
│  • Session management                   │
│  • Audit logging                        │
│  • Metrics tracking                     │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│    External Services Layer              │
│  • GLM/Z.AI API                         │
│  • LangSmith tracing                    │
│  • Export services (PDF, etc.)          │
└─────────────────────────────────────────┘
```

## LangGraph Workflow

The core spec generation uses a **state machine**:

```python
# State definition
class SpecState(TypedDict):
    session_id: str          # Session tracking
    idea: str                # Original idea
    current_layer: str       # Which layer we're on
    confidence: float        # Current confidence score
    layer_outputs: Dict      # Completed layers
    probe_results: List      # All probe results
    refinement_count: int    # How many refinements
    completed: bool          # Done?

# Workflow graph
START
  ↓
[Elaborate Layer]  ← Main work happens here
  ↓
[Run Probes]       ← Validate layer
  ↓
Decision: Confidence OK?
  ├─ NO → [Refine Layer] → [Run Probes] (loop)
  └─ YES → [Next Layer]
              ↓
         Decision: More layers?
              ├─ YES → [Elaborate Layer] (next layer)
              └─ NO → [Finalize] → END
```

### Key Features

1. **Conditional Edges**: Decision points based on confidence
2. **Cycles**: Refinement loops until confidence threshold
3. **Checkpointing**: Save state at each node (resume sessions)
4. **State Management**: Automatic state passing between nodes

## Component Breakdown

### 1. Agent Layer (`src/agent.py`)

**Uses LangGraph for:**
- State machine definition
- Node functions (elaborate, probe, refine)
- Conditional routing
- Checkpointing

**Key functions:**
```python
def elaborate_layer(state) -> state
    # Use LangChain LLM to elaborate
    # Save to database
    # Update state

def run_probes(state) -> state
    # Generate probes via LLM
    # Execute probes
    # Update confidence

def should_refine(state) -> str
    # Conditional routing
    # Returns: "refine" or "next_layer"
```

### 2. LLM Integration

**LangChain handles:**
- OpenAI-compatible API wrapper
- Automatic retries
- Token counting
- Streaming support

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="glm-4-plus",
    openai_api_base="https://api.z.ai/api/paas/v4/",
    openai_api_key=settings.glm_api_key,
    max_retries=3,
    request_timeout=60
)

# Just call it - retries, errors handled automatically
response = llm.invoke(messages)
```

### 3. Database Layer (`src/db.py`)

**SQLAlchemy models:**
- `Session`: Spec generation sessions
- `LayerOutput`: Saved layer content
- `ProbeResult`: Probe execution results
- `AuditLog`: Complete audit trail
- `LLMCall`: API usage tracking
- `ExportHistory`: Export tracking

**Features:**
- Automatic relationships
- Indexed queries
- Transaction management
- Migration support (Alembic)

### 4. Observability

**LangSmith Integration:**
```python
export LANGCHAIN_TRACING_V2=true
export LANGCHAIN_API_KEY=your-key
export LANGCHAIN_PROJECT=spec-agent

# All LLM calls automatically traced
# View at: https://smith.langchain.com/
```

**Custom Audit:**
- Every action logged
- User tracking
- Cost tracking
- Performance metrics

## Enterprise Features

### 1. Session Management

```python
# Create session
session_id = sm.create_session(idea, user_id="john@example.com")

# Pause (automatic via checkpointing)
# Resume later
session_state = resume_session(session_id)
```

### 2. Multi-format Export

```python
# Export to markdown, PDF, JSON
export_session(session_id, format="pdf")
export_session(session_id, format="json")
```

### 3. Cost Tracking

```python
# Automatic tracking of:
- Total tokens
- API calls
- Estimated cost
- Cache hit rate
```

### 4. Statistics

```python
make stats
# Shows:
- Sessions (total, completed, failed)
- Probe success rate
- Average confidence
- Cost summary
```

## Why This Approach Wins

### Development Speed

| Task | Custom | LangChain/Graph |
|------|--------|-----------------|
| State management | 200 LOC | 10 LOC |
| Retry logic | 50 LOC | 0 LOC (built-in) |
| Checkpointing | 150 LOC | 1 line |
| Tracing | 100 LOC | 2 env vars |
| Testing | Custom | Standard tools |

### Reliability

- **Battle-tested**: Used by thousands of production apps
- **Community**: Active development + support
- **Patterns**: Best practices built-in
- **Updates**: New LLM features supported quickly

### Observability

**LangSmith gives you:**
- Full trace of agent execution
- LLM call visualization
- Token usage per step
- Latency tracking
- Error debugging

### Future-Proof

**Easy to:**
- Swap LLM providers (just change config)
- Add new tools (LangChain decorators)
- Modify workflow (edit graph)
- Scale (built-in async)

## Comparison Table

| Feature | Custom Agent | LangChain/Graph |
|---------|--------------|-----------------|
| **Setup** | Complex | `pip install langchain langgraph` |
| **State** | Manual dict passing | TypedDict with annotations |
| **Memory** | Custom implementation | Built-in |
| **Retry** | Try/except + loops | Automatic |
| **Checkpointing** | Custom serialization | SQLite/Postgres checkpointer |
| **Tracing** | Custom logging | LangSmith |
| **Testing** | Custom mocks | pytest-langchain |
| **Docs** | Write yourself | Excellent docs |
| **Community** | You alone | 100k+ devs |
| **Maintenance** | All on you | Actively maintained |

## API Key Note

You provided: `your-api-key-here`

This is configured in `.env.example`. To use:

```bash
# Set in environment
export GLM_API_KEY=your-api-key-here
export GLM_BASE_URL=https://api.z.ai/api/paas/v4/
export GLM_MODEL=glm-4.7

# Or create .env file
cp .env.example .env
# Edit .env with your key
```

## Usage Example

```bash
# 1. Install (zero setup)
make install

# 2. Configure API key
export GLM_API_KEY=your-api-key-here

# 3. Run
make run IDEA="A marketplace for local farmers"

# 4. View results
make sessions
make stats
make audit
```

## Next Steps

1. **Try it**: Run a spec generation
2. **Customize**: Edit `src/agent.py` workflow
3. **Extend**: Add new layers in `src/layers.py`
4. **Deploy**: Use Docker or deploy as API
5. **Monitor**: Enable LangSmith tracing

## Key Takeaway

> **Don't build agent infrastructure from scratch.**
>
> Use LangChain/LangGraph and focus on your business logic (spec generation, probes, validation). Let the framework handle state, retries, checkpointing, tracing.

This is why modern agent development uses frameworks like:
- LangChain/LangGraph (Python)
- LangChain.js (TypeScript)
- Semantic Kernel (C#)
- AutoGen (Microsoft)
- CrewAI (multi-agent)

**Result**: Faster development, better reliability, easier maintenance.
