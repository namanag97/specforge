"""Audit logging system."""

import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from contextlib import contextmanager
import structlog

from src.db import AuditLog, LLMCall, get_db
from src.config import settings

# Configure structured logging
logger = structlog.get_logger()


class AuditLogger:
    """Enterprise audit logger."""

    def __init__(self, session_id: Optional[str] = None, user_id: Optional[str] = None):
        self.session_id = session_id
        self.user_id = user_id or "system"

    def log_event(
        self,
        event_type: str,
        action: str,
        resource: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ):
        """Log an audit event."""
        if not settings.audit_enabled:
            return

        db = next(get_db())
        try:
            audit_log = AuditLog(
                session_id=self.session_id,
                timestamp=datetime.utcnow(),
                event_type=event_type,
                actor=self.user_id,
                action=action,
                resource=resource,
                details=details,
                success=success,
                error_message=error_message
            )
            db.add(audit_log)
            db.commit()

            # Also log to structured logger
            logger.info(
                "audit_event",
                event_type=event_type,
                action=action,
                resource=resource,
                success=success,
                session_id=self.session_id
            )
        except Exception as e:
            logger.error("Failed to write audit log", error=str(e))
        finally:
            db.close()

    def log_llm_call(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        latency_ms: int,
        success: bool = True,
        error_message: Optional[str] = None,
        cached: bool = False
    ):
        """Log an LLM API call."""
        db = next(get_db())
        try:
            # Rough cost estimation (adjust based on actual GLM pricing)
            cost_per_1k_tokens = 0.01  # Example: $0.01 per 1K tokens
            total_tokens = prompt_tokens + completion_tokens
            cost_usd = (total_tokens / 1000) * cost_per_1k_tokens

            llm_call = LLMCall(
                session_id=self.session_id,
                timestamp=datetime.utcnow(),
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost_usd=cost_usd,
                latency_ms=latency_ms,
                success=success,
                error_message=error_message,
                cached=cached
            )
            db.add(llm_call)
            db.commit()

            logger.info(
                "llm_call",
                model=model,
                tokens=total_tokens,
                cost_usd=cost_usd,
                latency_ms=latency_ms,
                cached=cached
            )
        except Exception as e:
            logger.error("Failed to log LLM call", error=str(e))
        finally:
            db.close()

    def log_layer_start(self, layer_name: str):
        """Log layer processing start."""
        self.log_event(
            event_type="layer_start",
            action="start",
            resource=layer_name,
            details={"layer": layer_name}
        )

    def log_layer_complete(self, layer_name: str, confidence: float):
        """Log layer completion."""
        self.log_event(
            event_type="layer_complete",
            action="complete",
            resource=layer_name,
            details={"layer": layer_name, "confidence": confidence}
        )

    def log_probe_execution(
        self,
        layer_name: str,
        question: str,
        passed: bool,
        confidence_delta: float
    ):
        """Log probe execution."""
        self.log_event(
            event_type="probe_execution",
            action="execute",
            resource=layer_name,
            details={
                "question": question,
                "passed": passed,
                "confidence_delta": confidence_delta
            }
        )

    def log_refinement(self, layer_name: str, attempt: int):
        """Log layer refinement."""
        self.log_event(
            event_type="refinement",
            action="refine",
            resource=layer_name,
            details={"attempt": attempt}
        )

    def log_session_start(self, idea: str):
        """Log session start."""
        self.log_event(
            event_type="session_start",
            action="start",
            resource="session",
            details={"idea": idea}
        )

    def log_session_complete(self, confidence: float):
        """Log session completion."""
        self.log_event(
            event_type="session_complete",
            action="complete",
            resource="session",
            details={"final_confidence": confidence}
        )

    def log_export(self, format: str, file_path: str):
        """Log spec export."""
        self.log_event(
            event_type="export",
            action="export",
            resource="spec",
            details={"format": format, "file_path": file_path}
        )


@contextmanager
def audit_context(session_id: str, user_id: str = "system"):
    """Context manager for audit logging."""
    auditor = AuditLogger(session_id=session_id, user_id=user_id)
    try:
        yield auditor
    except Exception as e:
        auditor.log_event(
            event_type="error",
            action="exception",
            resource="system",
            success=False,
            error_message=str(e)
        )
        raise


def view_recent_logs(limit: int = 50, event_type: Optional[str] = None):
    """View recent audit logs."""
    from rich.console import Console
    from rich.table import Table

    console = Console()

    db = next(get_db())
    try:
        query = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit)

        if event_type:
            query = query.filter(AuditLog.event_type == event_type)

        logs = query.all()

        if not logs:
            console.print("[yellow]No audit logs found[/yellow]")
            return

        table = Table(title=f"Recent Audit Logs (Last {limit})")
        table.add_column("Timestamp", style="cyan")
        table.add_column("Event", style="green")
        table.add_column("Action", style="blue")
        table.add_column("Resource", style="magenta")
        table.add_column("Status", style="yellow")

        for log in logs:
            status = "✓" if log.success else "✗"
            table.add_row(
                log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                log.event_type,
                log.action,
                log.resource or "-",
                status
            )

        console.print(table)

    finally:
        db.close()


def get_session_audit_trail(session_id: str) -> list:
    """Get complete audit trail for a session."""
    db = next(get_db())
    try:
        logs = db.query(AuditLog).filter(
            AuditLog.session_id == session_id
        ).order_by(AuditLog.timestamp).all()

        return [
            {
                "timestamp": log.timestamp.isoformat(),
                "event_type": log.event_type,
                "action": log.action,
                "resource": log.resource,
                "details": log.details,
                "success": log.success
            }
            for log in logs
        ]
    finally:
        db.close()


def get_cost_summary(days: int = 30) -> Dict[str, Any]:
    """Get cost summary for LLM usage."""
    db = next(get_db())
    try:
        cutoff = datetime.utcnow() - timedelta(days=days)

        calls = db.query(LLMCall).filter(LLMCall.timestamp >= cutoff).all()

        total_calls = len(calls)
        total_tokens = sum(c.total_tokens for c in calls)
        total_cost = sum(c.cost_usd for c in calls)
        avg_latency = sum(c.latency_ms for c in calls) / total_calls if total_calls > 0 else 0
        cached_calls = sum(1 for c in calls if c.cached)

        return {
            "period_days": days,
            "total_calls": total_calls,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 2),
            "average_latency_ms": round(avg_latency, 2),
            "cached_calls": cached_calls,
            "cache_hit_rate": round(cached_calls / total_calls * 100, 2) if total_calls > 0 else 0
        }
    finally:
        db.close()
