"""Session management for spec generation."""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any, List
import structlog

from src.db import Session, LayerOutput, ProbeResult, get_db
from src.audit import AuditLogger

logger = structlog.get_logger()


class SessionManager:
    """Manage spec generation sessions."""

    def __init__(self):
        self.db = next(get_db())

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.db.close()

    def create_session(
        self,
        idea: str,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a new spec generation session.

        Args:
            idea: User's idea
            user_id: Optional user identifier
            metadata: Optional metadata

        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())

        session = Session(
            id=session_id,
            idea=idea,
            status="in_progress",
            confidence=0.5,
            started_at=datetime.utcnow(),
            user_id=user_id,
            metadata=metadata or {}
        )

        self.db.add(session)
        self.db.commit()

        auditor = AuditLogger(session_id=session_id, user_id=user_id)
        auditor.log_session_start(idea)

        logger.info("session_created", session_id=session_id, idea=idea[:100])

        return session_id

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID."""
        return self.db.query(Session).filter(Session.id == session_id).first()

    def update_session_confidence(self, session_id: str, confidence: float):
        """Update session confidence score."""
        session = self.get_session(session_id)
        if session:
            session.confidence = confidence
            self.db.commit()

    def complete_session(self, session_id: str, final_confidence: float):
        """Mark session as completed."""
        session = self.get_session(session_id)
        if session:
            session.status = "completed"
            session.confidence = final_confidence
            session.completed_at = datetime.utcnow()
            self.db.commit()

            auditor = AuditLogger(session_id=session_id)
            auditor.log_session_complete(final_confidence)

            logger.info("session_completed", session_id=session_id, confidence=final_confidence)

    def fail_session(self, session_id: str, error_message: str):
        """Mark session as failed."""
        session = self.get_session(session_id)
        if session:
            session.status = "failed"
            session.completed_at = datetime.utcnow()
            if session.metadata is None:
                session.metadata = {}
            session.metadata["error"] = error_message
            self.db.commit()

            logger.error("session_failed", session_id=session_id, error=error_message)

    def save_layer_output(
        self,
        session_id: str,
        layer_name: str,
        content: str,
        confidence: float,
        version: int = 1
    ):
        """Save layer output."""
        layer_output = LayerOutput(
            session_id=session_id,
            layer_name=layer_name,
            content=content,
            confidence=confidence,
            version=version,
            created_at=datetime.utcnow()
        )

        self.db.add(layer_output)
        self.db.commit()

        logger.info(
            "layer_saved",
            session_id=session_id,
            layer=layer_name,
            version=version
        )

    def save_probe_result(
        self,
        session_id: str,
        layer_name: str,
        question: str,
        rationale: str,
        passed: bool,
        reasoning: str,
        concerns: Optional[List[str]],
        confidence_delta: float
    ):
        """Save probe execution result."""
        probe_result = ProbeResult(
            session_id=session_id,
            layer_name=layer_name,
            question=question,
            rationale=rationale,
            passed=passed,
            reasoning=reasoning,
            concerns=concerns,
            confidence_delta=confidence_delta,
            executed_at=datetime.utcnow()
        )

        self.db.add(probe_result)
        self.db.commit()

        auditor = AuditLogger(session_id=session_id)
        auditor.log_probe_execution(layer_name, question, passed, confidence_delta)

        logger.info(
            "probe_saved",
            session_id=session_id,
            layer=layer_name,
            passed=passed
        )

    def get_layer_outputs(self, session_id: str) -> List[LayerOutput]:
        """Get all layer outputs for a session."""
        return self.db.query(LayerOutput).filter(
            LayerOutput.session_id == session_id
        ).order_by(LayerOutput.created_at).all()

    def get_probe_results(self, session_id: str) -> List[ProbeResult]:
        """Get all probe results for a session."""
        return self.db.query(ProbeResult).filter(
            ProbeResult.session_id == session_id
        ).order_by(ProbeResult.executed_at).all()

    def list_sessions(
        self,
        status: Optional[str] = None,
        limit: int = 50
    ) -> List[Session]:
        """List sessions with optional filtering."""
        query = self.db.query(Session).order_by(Session.started_at.desc())

        if status:
            query = query.filter(Session.status == status)

        return query.limit(limit).all()

    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get comprehensive session summary."""
        session = self.get_session(session_id)
        if not session:
            return None

        layers = self.get_layer_outputs(session_id)
        probes = self.get_probe_results(session_id)

        total_probes = len(probes)
        passed_probes = sum(1 for p in probes if p.passed)

        return {
            "id": session.id,
            "idea": session.idea,
            "status": session.status,
            "confidence": session.confidence,
            "started_at": session.started_at.isoformat(),
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
            "duration_seconds": (
                (session.completed_at - session.started_at).total_seconds()
                if session.completed_at else None
            ),
            "layers_completed": len(layers),
            "total_probes": total_probes,
            "passed_probes": passed_probes,
            "failed_probes": total_probes - passed_probes,
            "probe_success_rate": (passed_probes / total_probes * 100) if total_probes > 0 else 0,
            "metadata": session.metadata
        }

    def delete_session(self, session_id: str):
        """Delete a session and all related data."""
        session = self.get_session(session_id)
        if session:
            self.db.delete(session)
            self.db.commit()
            logger.info("session_deleted", session_id=session_id)


def resume_session(session_id: str) -> Optional[Dict[str, Any]]:
    """
    Resume a paused session.

    Returns session state for continuation.
    """
    with SessionManager() as sm:
        session = sm.get_session(session_id)
        if not session:
            logger.warning("session_not_found", session_id=session_id)
            return None

        if session.status == "completed":
            logger.warning("session_already_complete", session_id=session_id)
            return None

        layers = sm.get_layer_outputs(session_id)
        probes = sm.get_probe_results(session_id)

        # Build state for resumption
        layer_outputs = {
            layer.layer_name: layer.content
            for layer in layers
        }

        completed_layers = list(layer_outputs.keys())

        return {
            "session_id": session.id,
            "idea": session.idea,
            "confidence": session.confidence,
            "completed_layers": completed_layers,
            "layer_outputs": layer_outputs,
            "probe_history": [
                {
                    "layer": p.layer_name,
                    "question": p.question,
                    "passed": p.passed,
                    "reasoning": p.reasoning
                }
                for p in probes
            ]
        }
