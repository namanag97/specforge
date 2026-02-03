# Contributing to SpecForge

First off, thank you for considering contributing to SpecForge! 🎉

## Code of Conduct

This project and everyone participating in it is governed by our Code of Conduct. By participating, you are expected to uphold this code.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check existing issues. When you create a bug report, include as many details as possible:

* **Use a clear and descriptive title**
* **Describe the exact steps to reproduce the problem**
* **Provide specific examples**
* **Describe the behavior you observed and what you expected**
* **Include screenshots if applicable**
* **Include your environment** (OS, Python version, etc.)

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, include:

* **Use a clear and descriptive title**
* **Provide a detailed description of the suggested enhancement**
* **Provide specific examples to demonstrate the steps**
* **Describe the current behavior** and **explain the behavior you expected**
* **Explain why this enhancement would be useful**

### Pull Requests

* Fill in the required template
* Do not include issue numbers in the PR title
* Follow the Python styleguide (PEP 8)
* Include tests when adding features
* Update documentation when changing behavior
* End all files with a newline

## Development Setup

### 1. Fork and Clone

```bash
# Fork the repo on GitHub, then:
git clone https://github.com/YOUR_USERNAME/specforge.git
cd specforge
```

### 2. Set Up Environment

```bash
# Install dependencies
make install

# Or manually:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt  # If available
```

### 3. Configure

```bash
# Copy example config
cp .env.example .env

# Add your test API key
echo "GLM_API_KEY=your-test-key" >> .env
```

### 4. Run Tests

```bash
make test

# Or:
pytest tests/ -v
```

### 5. Start Development

```bash
# Start web UI
make web

# Or CLI
python -m src.cli --help
```

## Development Workflow

### Branch Naming

* `feature/your-feature-name` - New features
* `fix/bug-description` - Bug fixes
* `docs/what-docs` - Documentation updates
* `refactor/what-refactor` - Code refactoring

### Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add PDF export with custom styling
fix: resolve session resume bug
docs: update installation instructions
refactor: simplify probe generation logic
test: add tests for layer validation
chore: update dependencies
```

### Code Style

* Follow PEP 8
* Use type hints where applicable
* Write docstrings for public functions
* Keep functions focused and small
* Use meaningful variable names

**Example:**

```python
def generate_probes(
    layer_name: str,
    layer_content: str,
    idea: str,
    auditor: Optional[AuditLogger] = None
) -> List[Dict]:
    """
    Generate probes to validate current layer.

    Args:
        layer_name: Name of current layer
        layer_content: What has been decided in this layer
        idea: Original user idea
        auditor: Optional audit logger

    Returns:
        List of probe dicts with 'question' and 'rationale'
    """
    # Implementation...
```

### Testing

* Write tests for new features
* Ensure existing tests pass
* Aim for >80% coverage on new code

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test
pytest tests/test_probes.py -k test_probe_generation
```

## Project Structure

```
specforge/
├── src/               # Source code
│   ├── agent.py       # LangGraph workflow
│   ├── cli.py         # CLI interface
│   ├── web_ui.py      # Streamlit web UI
│   └── ...
├── tests/             # Test suite
├── docs/              # Documentation
├── Makefile           # Common commands
└── README.md          # Main documentation
```

## Adding New Features

### 1. New Layer

Edit `src/layers.py`:

```python
LAYERS = {
    # ...existing layers...
    "your_layer": {
        "name": "Your Layer",
        "order": 5,
        "focus_areas": [
            "Question 1?",
            "Question 2?"
        ],
        "output_template": """..."""
    }
}
```

### 2. New Export Format

Add to `src/export.py`:

```python
def _export_your_format(self, ...):
    """Export as your format."""
    # Implementation
```

### 3. New LLM Provider

LangChain makes this easy! Just update config:

```python
# src/config.py
llm_provider: str = "openai"  # or "anthropic", "cohere", etc.
```

## Documentation

* Update README.md for user-facing changes
* Update ARCHITECTURE.md for architectural changes
* Add docstrings to new functions/classes
* Update QUICK_START.md for workflow changes

## Pull Request Process

1. **Create PR from your fork**
2. **Fill out the PR template**
3. **Ensure all tests pass**
4. **Update documentation**
5. **Request review**
6. **Address feedback**
7. **Squash commits if requested**
8. **Celebrate! 🎉**

## Getting Help

* **Questions?** Open a GitHub Discussion
* **Bug?** Open an Issue
* **Security?** Email security@specforge.dev (or open private issue)

## Recognition

Contributors will be:
* Listed in CONTRIBUTORS.md
* Mentioned in release notes
* Given credit in relevant documentation

Thank you for contributing to SpecForge! 🚀
