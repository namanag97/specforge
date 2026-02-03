#!/usr/bin/env python3
"""Enterprise CLI for Spec Generation Agent."""

import sys
import click
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from src.config import settings
from src.db import init_db
from src.session import SessionManager, resume_session
from src.audit import AuditLogger, view_recent_logs
from src.stats import show_stats, show_recent_sessions, show_session_detail
from src.export import export_session
from src import agent

console = Console()


@click.group()
@click.version_option(version="2.0.0")
def cli():
    """Spec Generation Agent - Enterprise Edition

    Transform ideas into validated, implementation-ready specifications.
    """
    # Ensure database is initialized
    try:
        init_db()
    except Exception as e:
        console.print(f"[red]Database initialization error: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option("--idea", "-i", required=True, help="The idea to generate a spec for")
@click.option("--output", "-o", default=None, help="Output filename (markdown)")
@click.option("--user", "-u", default="cli", help="User ID for audit trail")
@click.option("--resume", "-r", default=None, help="Resume from session ID")
@click.option("--export-format", "-f", multiple=True, default=["markdown"], help="Export formats (markdown, pdf, json)")
def generate(idea: str, output: str, user: str, resume: str, export_format: tuple):
    """Generate a new spec from an idea."""

    # Validate API key
    if not settings.validate_api_key():
        console.print(
            "[red]Error: GLM_API_KEY not set[/red]\n\n"
            "Please set your API key:\n"
            "  export GLM_API_KEY=your-key-here\n"
        )
        sys.exit(1)

    try:
        if resume:
            # Resume existing session
            console.print(f"[yellow]Resuming session {resume}...[/yellow]\n")
            session_state = resume_session(resume)

            if not session_state:
                console.print(f"[red]Could not resume session {resume}[/red]")
                sys.exit(1)

            session_id = session_state["session_id"]
            # Continue generation from where we left off
            agent.continue_generation(session_state, user_id=user)
        else:
            # New session
            session_id = agent.generate_spec(idea, output_file=output, user_id=user)

        # Export to requested formats
        if session_id:
            for fmt in export_format:
                if fmt != "markdown" or not output:  # Skip markdown if already saved
                    try:
                        file_path = export_session(session_id, format=fmt)
                        console.print(f"[green]✓ Exported {fmt}: {file_path}[/green]")
                    except Exception as e:
                        console.print(f"[yellow]Warning: Could not export {fmt}: {e}[/yellow]")

    except KeyboardInterrupt:
        console.print("\n[yellow]Generation interrupted by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        if settings.debug:
            raise
        sys.exit(1)


@cli.command()
@click.option("--limit", "-l", default=10, help="Number of sessions to show")
def sessions(limit: int):
    """List recent sessions."""
    show_recent_sessions(limit)


@cli.command()
@click.argument("session_id")
def show(session_id: str):
    """Show details for a specific session."""
    show_session_detail(session_id)


@cli.command()
@click.option("--days", "-d", default=30, help="Number of days to include")
def stats(days: int):
    """Show usage statistics."""
    show_stats(days)


@cli.command()
@click.argument("session_id")
@click.option("--format", "-f", default="markdown", help="Export format (markdown, pdf, json)")
@click.option("--output", "-o", default=None, help="Output filename")
def export(session_id: str, format: str, output: str):
    """Export a spec to different formats."""
    try:
        file_path = export_session(session_id, format=format, output_file=output)
        console.print(f"[green]✓ Exported to {file_path}[/green]")
    except Exception as e:
        console.print(f"[red]Export failed: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.option("--limit", "-l", default=50, help="Number of logs to show")
@click.option("--type", "-t", default=None, help="Filter by event type")
def audit(limit: int, type: str):
    """View audit logs."""
    view_recent_logs(limit, event_type=type)


@cli.command()
@click.argument("session_id")
def delete(session_id: str):
    """Delete a session and all its data."""
    if click.confirm(f"Are you sure you want to delete session {session_id}?"):
        with SessionManager() as sm:
            sm.delete_session(session_id)
            console.print(f"[green]✓ Session {session_id} deleted[/green]")
    else:
        console.print("[yellow]Cancelled[/yellow]")


@cli.command()
def config():
    """Show current configuration."""
    console.print("\n[bold blue]Current Configuration[/bold blue]\n")

    config_text = f"""
**Environment:** {settings.environment}
**Debug:** {settings.debug}
**Log Level:** {settings.log_level}

**GLM Configuration:**
- Model: {settings.glm_model}
- Base URL: {settings.glm_base_url}
- API Key: {"Set ✓" if settings.glm_api_key else "Not set ✗"}
- Timeout: {settings.glm_timeout}s
- Max Retries: {settings.glm_max_retries}

**Database:**
- URL: {settings.database_url}
- Path: {settings.get_db_path() or "N/A"}

**Features:**
- Audit: {"Enabled" if settings.audit_enabled else "Disabled"}
- Cache: {"Enabled" if settings.cache_enabled else "Disabled"}
- Rate Limiting: {"Enabled" if settings.rate_limit_enabled else "Disabled"}
- Metrics: {"Enabled" if settings.metrics_enabled else "Disabled"}

**Confidence Settings:**
- Min to Proceed: {settings.min_confidence_to_proceed}
- Probe Pass Boost: +{settings.probe_pass_boost}
- Probe Fail Penalty: {settings.probe_fail_penalty}
- Max Refinements: {settings.max_refinements}
"""

    console.print(Panel(config_text, border_style="blue"))


@cli.command()
def health():
    """Check system health."""
    console.print("\n[bold blue]System Health Check[/bold blue]\n")

    checks = []

    # Check API key
    if settings.validate_api_key():
        checks.append(("✅", "API Key", "Configured"))
    else:
        checks.append(("❌", "API Key", "Not set"))

    # Check database
    try:
        from src.db import get_db
        next(get_db())
        checks.append(("✅", "Database", "Connected"))
    except Exception as e:
        checks.append(("❌", "Database", f"Error: {e}"))

    # Check directories
    from src.config import DATA_DIR, LOGS_DIR, OUTPUT_DIR, CACHE_DIR
    for dir_name, dir_path in [("Data", DATA_DIR), ("Logs", LOGS_DIR), ("Output", OUTPUT_DIR), ("Cache", CACHE_DIR)]:
        if dir_path.exists():
            checks.append(("✅", f"{dir_name} Directory", str(dir_path)))
        else:
            checks.append(("⚠️", f"{dir_name} Directory", "Missing"))

    for status, component, message in checks:
        console.print(f"{status} [cyan]{component:20}[/cyan] {message}")

    console.print()


if __name__ == "__main__":
    cli()
