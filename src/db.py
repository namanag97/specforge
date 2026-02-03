"""Database models and initialization."""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    create_engine,
    Column,
    String,
    Text,
    Integer,
    Float,
    Boolean,
    DateTime,
    JSON,
    ForeignKey,
    Index
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from src.config import settings

Base = declarative_base()


class Session(Base):
    """Spec generation session."""

    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    idea = Column(Text, nullable=False)
    status = Column(String(20), default="in_progress")  # in_progress, completed, failed
    confidence = Column(Float, default=0.5)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    user_id = Column(String(100), nullable=True)
    metadata = Column(JSON, nullable=True)

    # Relationships
    layers = relationship("LayerOutput", back_populates="session", cascade="all, delete-orphan")
    probes = relationship("ProbeResult", back_populates="session", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_session_status", "status"),
        Index("idx_session_started", "started_at"),
    )


class LayerOutput(Base):
    """Layer output for a session."""

    __tablename__ = "layer_outputs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False)
    layer_name = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    confidence = Column(Float, default=0.5)
    version = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    session = relationship("Session", back_populates="layers")

    __table_args__ = (
        Index("idx_layer_session", "session_id"),
        Index("idx_layer_name", "layer_name"),
    )


class ProbeResult(Base):
    """Probe execution result."""

    __tablename__ = "probe_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False)
    layer_name = Column(String(50), nullable=False)
    question = Column(Text, nullable=False)
    rationale = Column(Text, nullable=True)
    passed = Column(Boolean, nullable=False)
    reasoning = Column(Text, nullable=True)
    concerns = Column(JSON, nullable=True)
    confidence_delta = Column(Float, default=0.0)
    executed_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    session = relationship("Session", back_populates="probes")

    __table_args__ = (
        Index("idx_probe_session", "session_id"),
        Index("idx_probe_layer", "layer_name"),
    )


class AuditLog(Base):
    """Audit log for tracking all operations."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    event_type = Column(String(50), nullable=False)  # llm_call, probe_run, layer_complete, etc.
    actor = Column(String(100), nullable=True)  # user_id or system
    action = Column(String(100), nullable=False)
    resource = Column(String(100), nullable=True)
    details = Column(JSON, nullable=True)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)

    # Relationships
    session = relationship("Session", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_timestamp", "timestamp"),
        Index("idx_audit_event_type", "event_type"),
        Index("idx_audit_session", "session_id"),
    )


class LLMCall(Base):
    """Track LLM API calls for cost/performance monitoring."""

    __tablename__ = "llm_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    model = Column(String(50), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    latency_ms = Column(Integer, default=0)
    success = Column(Boolean, default=True)
    error_message = Column(Text, nullable=True)
    cached = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_llm_timestamp", "timestamp"),
        Index("idx_llm_session", "session_id"),
    )


class ExportHistory(Base):
    """Track spec exports."""

    __tablename__ = "export_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), nullable=False)
    format = Column(String(20), nullable=False)  # markdown, pdf, json
    file_path = Column(String(500), nullable=False)
    exported_at = Column(DateTime, default=datetime.utcnow)
    exported_by = Column(String(100), nullable=True)

    __table_args__ = (
        Index("idx_export_session", "session_id"),
    )


# Database engine and session
engine = None
SessionLocal = None


def init_db():
    """Initialize database."""
    global engine, SessionLocal

    engine = create_engine(
        settings.database_url,
        echo=settings.database_echo,
        connect_args={"check_same_thread": False} if "sqlite" in settings.database_url else {}
    )

    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    print(f"✓ Database initialized at {settings.get_db_path() or settings.database_url}")


def get_db():
    """Get database session."""
    if SessionLocal is None:
        init_db()

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate():
    """Run database migrations (placeholder for Alembic)."""
    # In production, use Alembic for migrations
    # For now, just recreate tables
    init_db()
    print("✓ Migrations complete")


def cleanup_old_sessions(retention_days: int = 90):
    """Clean up old sessions and logs."""
    from datetime import timedelta

    cutoff_date = datetime.utcnow() - timedelta(days=retention_days)

    db = next(get_db())
    try:
        # Delete old completed sessions
        deleted = db.query(Session).filter(
            Session.completed_at < cutoff_date,
            Session.status == "completed"
        ).delete()

        # Delete old audit logs
        db.query(AuditLog).filter(AuditLog.timestamp < cutoff_date).delete()

        db.commit()
        print(f"✓ Cleaned up {deleted} old sessions")
    finally:
        db.close()
