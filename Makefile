.PHONY: help install setup clean test run dev db-init db-migrate audit logs reset

# Default target
.DEFAULT_GOAL := help

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)Spec Generation Agent - Enterprise Edition$(NC)"
	@echo ""
	@echo "$(GREEN)Available targets:$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(BLUE)%-15s$(NC) %s\n", $$1, $$2}'

install: ## Install dependencies (auto-detects venv/uv/system)
	@echo "$(GREEN)Installing dependencies...$(NC)"
	@if command -v uv >/dev/null 2>&1; then \
		echo "$(BLUE)Using uv (fast!)$(NC)"; \
		UV_HTTP_TIMEOUT=120 uv pip install -r requirements.txt --no-cache; \
	elif command -v python3 >/dev/null 2>&1; then \
		echo "$(BLUE)Using pip$(NC)"; \
		python3 -m pip install -r requirements.txt --user; \
	else \
		echo "$(RED)Error: Python 3 not found$(NC)"; \
		exit 1; \
	fi
	@echo "$(GREEN)✓ Dependencies installed$(NC)"

setup: install db-init ## Complete first-time setup
	@echo ""
	@echo "$(GREEN)✓ Setup complete!$(NC)"
	@echo ""
	@echo "$(YELLOW)Next steps:$(NC)"
	@echo "  1. Set API key: export GLM_API_KEY=your-key"
	@echo "  2. Run agent: make run IDEA='Your idea here'"
	@echo "  3. View audit: make audit"
	@echo ""

db-init: ## Initialize database
	@echo "$(GREEN)Initializing database...$(NC)"
	@python3 -c "from src.db import init_db; init_db()" || (. venv/bin/activate && python -c "from src.db import init_db; init_db()")
	@echo "$(GREEN)✓ Database initialized at data/spec_agent.db$(NC)"

db-migrate: ## Run database migrations
	@echo "$(GREEN)Running migrations...$(NC)"
	@python3 -c "from src.db import migrate; migrate()" || (. venv/bin/activate && python -c "from src.db import migrate; migrate()")
	@echo "$(GREEN)✓ Migrations complete$(NC)"

run: ## Run the agent (usage: make run IDEA='your idea')
ifndef IDEA
	@echo "$(RED)Error: IDEA not set$(NC)"
	@echo "Usage: make run IDEA='A marketplace for local farmers'"
	@exit 1
endif
	@python3 -m src.cli --idea "$(IDEA)" || (. venv/bin/activate && python -m src.cli --idea "$(IDEA)")

dev: ## Run in development mode with verbose logging
	@export LOG_LEVEL=DEBUG && python3 -m src.cli || (. venv/bin/activate && python -m src.cli)

test: ## Run test suite
	@echo "$(GREEN)Running tests...$(NC)"
	@python3 -m pytest tests/ -v || (. venv/bin/activate && pytest tests/ -v)

audit: ## View audit logs
	@echo "$(BLUE)Recent audit logs:$(NC)"
	@python3 -c "from src.audit import view_recent_logs; view_recent_logs()" || (. venv/bin/activate && python -c "from src.audit import view_recent_logs; view_recent_logs()")

logs: ## Tail application logs
	@tail -f logs/agent.log 2>/dev/null || echo "$(YELLOW)No logs yet. Run 'make run' first.$(NC)"

clean: ## Clean generated files and caches
	@echo "$(YELLOW)Cleaning...$(NC)"
	@rm -rf __pycache__ src/__pycache__ tests/__pycache__
	@rm -rf .pytest_cache
	@rm -rf *.pyc src/*.pyc tests/*.pyc
	@rm -rf .coverage htmlcov
	@find . -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@echo "$(GREEN)✓ Cleaned$(NC)"

reset: clean ## Reset everything (database, logs, cache)
	@echo "$(RED)Warning: This will delete all data!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		rm -rf data/ logs/ cache/ output/; \
		echo "$(GREEN)✓ Reset complete$(NC)"; \
	else \
		echo "$(YELLOW)Cancelled$(NC)"; \
	fi

export: ## Export spec to different formats (usage: make export SESSION=abc123)
ifndef SESSION
	@echo "$(RED)Error: SESSION not set$(NC)"
	@echo "Usage: make export SESSION=abc123-def456"
	@exit 1
endif
	@python3 -m src.export --session "$(SESSION)" || (. venv/bin/activate && python -m src.export --session "$(SESSION)")

serve: ## Start API server
	@echo "$(GREEN)Starting API server...$(NC)"
	@python3 -m src.api || (. venv/bin/activate && python -m src.api)

web: ## Start Web UI (Streamlit)
	@echo "$(GREEN)Starting Web UI...$(NC)"
	@echo "$(BLUE)Opening http://localhost:8501$(NC)"
	@streamlit run src/web_ui.py || (. venv/bin/activate && streamlit run src/web_ui.py)

docker-build: ## Build Docker image
	@docker build -t spec-agent:latest .

docker-run: ## Run in Docker
	@docker run -it --rm \
		-v $(PWD)/data:/app/data \
		-v $(PWD)/output:/app/output \
		-e GLM_API_KEY=$(GLM_API_KEY) \
		spec-agent:latest

stats: ## Show usage statistics
	@python3 -c "from src.stats import show_stats; show_stats()" || (. venv/bin/activate && python -c "from src.stats import show_stats; show_stats()")

backup: ## Backup database and logs
	@echo "$(GREEN)Creating backup...$(NC)"
	@mkdir -p backups
	@tar -czf backups/backup_$$(date +%Y%m%d_%H%M%S).tar.gz data/ logs/
	@echo "$(GREEN)✓ Backup created in backups/$(NC)"
