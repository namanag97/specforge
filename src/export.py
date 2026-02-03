"""Export specs to multiple formats."""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import structlog

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import markdown2

from src.config import OUTPUT_DIR
from src.session import SessionManager
from src.spec_output import format_spec, format_spec_json
from src.db import ExportHistory, get_db

logger = structlog.get_logger()


class SpecExporter:
    """Export specs to different formats."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.session_manager = SessionManager()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session_manager.__exit__(exc_type, exc_val, exc_tb)

    def export(self, format: str = "markdown", output_file: Optional[str] = None) -> Path:
        """
        Export spec to specified format.

        Args:
            format: Export format (markdown, pdf, json)
            output_file: Optional output filename

        Returns:
            Path to exported file
        """
        if format not in ["markdown", "pdf", "json"]:
            raise ValueError(f"Unsupported format: {format}")

        # Get session data
        session = self.session_manager.get_session(self.session_id)
        if not session:
            raise ValueError(f"Session {self.session_id} not found")

        layers = self.session_manager.get_layer_outputs(self.session_id)
        probes = self.session_manager.get_probe_results(self.session_id)

        # Build data structures
        layer_outputs = {layer.layer_name: layer.content for layer in layers}

        probe_history = [
            {
                "probe": {"question": p.question, "rationale": p.rationale},
                "result": {
                    "passed": p.passed,
                    "reasoning": p.reasoning,
                    "concerns": p.concerns
                }
            }
            for p in probes
        ]

        risks = []
        for probe in probes:
            if not probe.passed and probe.concerns:
                risks.extend(probe.concerns)

        # Export based on format
        if format == "markdown":
            return self._export_markdown(
                session.idea,
                layer_outputs,
                probe_history,
                session.confidence,
                list(set(risks)),
                output_file
            )
        elif format == "pdf":
            return self._export_pdf(
                session.idea,
                layer_outputs,
                probe_history,
                session.confidence,
                list(set(risks)),
                output_file
            )
        elif format == "json":
            return self._export_json(
                session.idea,
                layer_outputs,
                probe_history,
                session.confidence,
                list(set(risks)),
                output_file
            )

    def _export_markdown(
        self,
        idea: str,
        layer_outputs: dict,
        probe_history: list,
        confidence: float,
        risks: list,
        output_file: Optional[str]
    ) -> Path:
        """Export as Markdown."""
        spec = format_spec(idea, layer_outputs, probe_history, confidence, risks, self.session_id)

        if output_file is None:
            output_file = f"spec_{self.session_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"

        file_path = OUTPUT_DIR / output_file
        with open(file_path, "w") as f:
            f.write(spec)

        self._record_export("markdown", str(file_path))
        logger.info("exported_markdown", file_path=str(file_path))

        return file_path

    def _export_pdf(
        self,
        idea: str,
        layer_outputs: dict,
        probe_history: list,
        confidence: float,
        risks: list,
        output_file: Optional[str]
    ) -> Path:
        """Export as PDF."""
        if output_file is None:
            output_file = f"spec_{self.session_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

        file_path = OUTPUT_DIR / output_file

        # Create PDF
        doc = SimpleDocTemplate(str(file_path), pagesize=letter)
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e3a8a'),
            spaceAfter=30
        )

        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2563eb'),
            spaceAfter=12
        )

        # Build content
        story = []

        # Title
        story.append(Paragraph(f"Specification: {idea}", title_style))
        story.append(Spacer(1, 0.2 * inch))

        # Metadata
        story.append(Paragraph(
            f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>"
            f"<b>Confidence:</b> {confidence:.2f}<br/>"
            f"<b>Session ID:</b> {self.session_id}",
            styles['Normal']
        ))
        story.append(Spacer(1, 0.3 * inch))

        # Layers
        layer_order = ["business", "product", "technical", "implementation"]
        for layer_name in layer_order:
            if layer_name in layer_outputs:
                story.append(Paragraph(f"{layer_name.title()} Layer", heading_style))

                # Convert markdown to paragraphs (simplified)
                content = layer_outputs[layer_name]
                for line in content.split('\n'):
                    if line.strip():
                        story.append(Paragraph(line, styles['Normal']))
                        story.append(Spacer(1, 0.1 * inch))

                story.append(Spacer(1, 0.2 * inch))

        # Risks
        story.append(PageBreak())
        story.append(Paragraph("Identified Risks", heading_style))
        for i, risk in enumerate(risks, 1):
            story.append(Paragraph(f"{i}. {risk}", styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))

        # Validation summary
        story.append(Spacer(1, 0.3 * inch))
        story.append(Paragraph("Validation Summary", heading_style))

        passed = sum(1 for p in probe_history if p["result"]["passed"])
        failed = len(probe_history) - passed

        story.append(Paragraph(
            f"<b>Total Probes:</b> {len(probe_history)}<br/>"
            f"<b>Passed:</b> {passed}<br/>"
            f"<b>Failed:</b> {failed}<br/>"
            f"<b>Confidence:</b> {confidence:.2f}",
            styles['Normal']
        ))

        # Build PDF
        doc.build(story)

        self._record_export("pdf", str(file_path))
        logger.info("exported_pdf", file_path=str(file_path))

        return file_path

    def _export_json(
        self,
        idea: str,
        layer_outputs: dict,
        probe_history: list,
        confidence: float,
        risks: list,
        output_file: Optional[str]
    ) -> Path:
        """Export as JSON."""
        spec_json = format_spec_json(
            idea, layer_outputs, probe_history, confidence, risks, self.session_id
        )

        if output_file is None:
            output_file = f"spec_{self.session_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        file_path = OUTPUT_DIR / output_file
        with open(file_path, "w") as f:
            json.dump(spec_json, f, indent=2)

        self._record_export("json", str(file_path))
        logger.info("exported_json", file_path=str(file_path))

        return file_path

    def _record_export(self, format: str, file_path: str):
        """Record export in database."""
        db = next(get_db())
        try:
            export_record = ExportHistory(
                session_id=self.session_id,
                format=format,
                file_path=file_path,
                exported_at=datetime.utcnow()
            )
            db.add(export_record)
            db.commit()
        finally:
            db.close()


def export_session(session_id: str, format: str = "markdown", output_file: Optional[str] = None) -> Path:
    """Convenience function to export a session."""
    with SpecExporter(session_id) as exporter:
        return exporter.export(format, output_file)
