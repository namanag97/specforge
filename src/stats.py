"""Statistics and reporting."""

from datetime import datetime, timedelta
from typing import Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.db import get_db, Session, LLMCall, ProbeResult
from src.audit import get_cost_summary

console = Console()


def show_stats(days: int = 30):
    """Show usage statistics."""
    console.print(f"\n[bold blue]Spec Agent Statistics (Last {days} days)[/bold blue]\n")

    db = next(get_db())
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)

        # Session stats
        total_sessions = db.query(Session).filter(Session.started_at >= cutoff).count()
        completed_sessions = db.query(Session).filter(
            Session.started_at >= cutoff,
            Session.status == "completed"
        ).count()
        failed_sessions = db.query(Session).filter(
            Session.started_at >= cutoff,
            Session.status == "failed"
        ).count()
        in_progress_sessions = db.query(Session).filter(
            Session.started_at >= cutoff,
            Session.status == "in_progress"
        ).count()

        # Confidence stats
        avg_confidence = db.query(Session).filter(
            Session.started_at >= cutoff,
            Session.status == "completed"
        ).with_entities(Session.confidence).all()

        avg_conf_value = (
            sum(c[0] for c in avg_confidence) / len(avg_confidence)
            if avg_confidence else 0
        )

        # Probe stats
        total_probes = db.query(ProbeResult).filter(
            ProbeResult.executed_at >= cutoff
        ).count()
        passed_probes = db.query(ProbeResult).filter(
            ProbeResult.executed_at >= cutoff,
            ProbeResult.passed == True
        ).count()

        # Session table
        session_table = Table(title="Session Statistics")
        session_table.add_column("Metric", style="cyan")
        session_table.add_column("Value", style="green")

        session_table.add_row("Total Sessions", str(total_sessions))
        session_table.add_row("Completed", str(completed_sessions))
        session_table.add_row("Failed", str(failed_sessions))
        session_table.add_row("In Progress", str(in_progress_sessions))
        session_table.add_row("Avg Confidence", f"{avg_conf_value:.2f}")

        console.print(session_table)
        console.print()

        # Probe table
        probe_table = Table(title="Probe Statistics")
        probe_table.add_column("Metric", style="cyan")
        probe_table.add_column("Value", style="green")

        probe_table.add_row("Total Probes", str(total_probes))
        probe_table.add_row("Passed", str(passed_probes))
        probe_table.add_row("Failed", str(total_probes - passed_probes))
        probe_table.add_row(
            "Success Rate",
            f"{(passed_probes / total_probes * 100):.1f}%" if total_probes > 0 else "N/A"
        )

        console.print(probe_table)
        console.print()

        # Cost summary
        cost_summary = get_cost_summary(days)
        cost_table = Table(title="Cost Summary")
        cost_table.add_column("Metric", style="cyan")
        cost_table.add_column("Value", style="yellow")

        cost_table.add_row("Total API Calls", str(cost_summary["total_calls"]))
        cost_table.add_row("Total Tokens", f"{cost_summary['total_tokens']:,}")
        cost_table.add_row("Total Cost", f"${cost_summary['total_cost_usd']:.2f}")
        cost_table.add_row("Avg Latency", f"{cost_summary['average_latency_ms']:.0f}ms")
        cost_table.add_row("Cache Hit Rate", f"{cost_summary['cache_hit_rate']:.1f}%")

        console.print(cost_table)

    finally:
        db.close()


def show_recent_sessions(limit: int = 10):
    """Show recent sessions."""
    console.print(f"\n[bold blue]Recent Sessions (Last {limit})[/bold blue]\n")

    db = next(get_db())
    try:
        sessions = db.query(Session).order_by(
            Session.started_at.desc()
        ).limit(limit).all()

        if not sessions:
            console.print("[yellow]No sessions found[/yellow]")
            return

        table = Table()
        table.add_column("ID", style="cyan")
        table.add_column("Idea", style="green")
        table.add_column("Status", style="yellow")
        table.add_column("Confidence", style="magenta")
        table.add_column("Started", style="blue")

        for session in sessions:
            status_icon = {
                "completed": "✅",
                "failed": "❌",
                "in_progress": "⏳"
            }.get(session.status, "❓")

            table.add_row(
                session.id[:8],
                session.idea[:50] + "..." if len(session.idea) > 50 else session.idea,
                f"{status_icon} {session.status}",
                f"{session.confidence:.2f}",
                session.started_at.strftime("%Y-%m-%d %H:%M")
            )

        console.print(table)

    finally:
        db.close()


def show_session_detail(session_id: str):
    """Show detailed information for a session."""
    from src.session import SessionManager

    with SessionManager() as sm:
        summary = sm.get_session_summary(session_id)

        if not summary:
            console.print(f"[red]Session {session_id} not found[/red]")
            return

        # Format summary as panel
        content = f"""
[bold]Idea:[/bold] {summary['idea']}

[bold]Status:[/bold] {summary['status']}
[bold]Confidence:[/bold] {summary['confidence']:.2f}
[bold]Started:[/bold] {summary['started_at']}
[bold]Completed:[/bold] {summary['completed_at'] or 'N/A'}

[bold]Layers Completed:[/bold] {summary['layers_completed']}/4
[bold]Total Probes:[/bold] {summary['total_probes']}
[bold]Passed Probes:[/bold] {summary['passed_probes']}
[bold]Failed Probes:[/bold] {summary['failed_probes']}
[bold]Probe Success Rate:[/bold] {summary['probe_success_rate']:.1f}%
"""

        if summary['duration_seconds']:
            content += f"\n[bold]Duration:[/bold] {summary['duration_seconds']:.0f} seconds"

        console.print(Panel(
            content,
            title=f"Session Details: {session_id[:8]}",
            border_style="blue"
        ))
