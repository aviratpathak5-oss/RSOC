import io

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import ScanJob, Finding
from schemas import ReportSummary, FindingOut

router = APIRouter()


@router.get("/report/{job_id}", status_code=200)
async def get_report(
    job_id: str,
    format: str = Query("json", enum=["json", "pdf"]),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ScanJob).where(ScanJob.job_id == job_id)
    )
    job = result.scalars().first()
    if not job:
        raise HTTPException(status_code=404, detail="Scan job not found")

    findings_result = await db.execute(
        select(Finding).where(Finding.job_id == job_id)
    )
    findings = findings_result.scalars().all()
    findings_out = [FindingOut.model_validate(f) for f in findings]

    severity_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    for f in findings:
        sev = f.severity.upper()
        if sev in severity_counts:
            severity_counts[sev] += 1

    if format == "json":
        return ReportSummary(
            job_id=job.job_id,
            target_url=job.target_url or "",
            overall_risk_score=job.overall_risk_score or 0.0,
            risk_label=job.risk_label or "SAFE",
            total_findings=len(findings),
            critical_count=severity_counts["CRITICAL"],
            high_count=severity_counts["HIGH"],
            medium_count=severity_counts["MEDIUM"],
            low_count=severity_counts["LOW"],
            info_count=severity_counts["INFO"],
            scanned_at=str(job.created_at),
            findings=findings_out,
        )

    # PDF generation
    pdf_buffer = _generate_pdf(job, findings, severity_counts)
    return StreamingResponse(
        io.BytesIO(pdf_buffer),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="security-report-{job_id}.pdf"'
        },
    )


def _generate_pdf(job, findings, counts):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    )

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    # Custom styles
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=24,
        spaceAfter=6,
        textColor=colors.HexColor("#1a1a2e"),
    )
    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=12,
        spaceAfter=20,
        textColor=colors.HexColor("#555555"),
    )
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=16,
        spaceAfter=12,
        textColor=colors.HexColor("#1a1a2e"),
    )

    # --- PAGE 1: Executive Summary ---
    story.append(Paragraph("API Security Assessment Report", title_style))
    story.append(Paragraph(
        f"Target: {job.target_url or 'N/A'} &nbsp;|&nbsp; Scanned: {job.created_at}",
        subtitle_style,
    ))
    story.append(Spacer(1, 20))

    # Risk score
    score = job.overall_risk_score or 0.0
    label = job.risk_label or "SAFE"
    score_color = _risk_color(label)
    score_style = ParagraphStyle(
        "ScoreStyle",
        parent=styles["Title"],
        fontSize=48,
        textColor=score_color,
        alignment=1,
    )
    story.append(Paragraph(f"{score:.1f}", score_style))
    label_style = ParagraphStyle(
        "LabelStyle",
        parent=styles["Normal"],
        fontSize=18,
        textColor=score_color,
        alignment=1,
        spaceAfter=30,
    )
    story.append(Paragraph(label, label_style))

    # Findings count table
    table_data = [
        ["Severity", "Count"],
        ["CRITICAL", str(counts.get("CRITICAL", 0))],
        ["HIGH", str(counts.get("HIGH", 0))],
        ["MEDIUM", str(counts.get("MEDIUM", 0))],
        ["LOW", str(counts.get("LOW", 0))],
        ["INFO", str(counts.get("INFO", 0))],
    ]
    t = Table(table_data, colWidths=[2.5 * inch, 1.5 * inch])
    sev_colors = {
        1: colors.HexColor("#dc2626"),
        2: colors.HexColor("#ea580c"),
        3: colors.HexColor("#d97706"),
        4: colors.HexColor("#2563eb"),
        5: colors.HexColor("#6b7280"),
    }
    t_style = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ])
    for i, (row_idx, color) in enumerate(sev_colors.items()):
        t_style.add("TEXTCOLOR", (0, row_idx), (0, row_idx), color)
    t.setStyle(t_style)
    story.append(t)

    if not findings:
        story.append(Spacer(1, 40))
        clean_style = ParagraphStyle(
            "CleanBill",
            parent=styles["Title"],
            fontSize=20,
            textColor=colors.HexColor("#16a34a"),
            alignment=1,
        )
        story.append(Paragraph("✓ Clean Bill of Health", clean_style))
        story.append(Paragraph(
            "No vulnerabilities were detected during this scan.",
            ParagraphStyle("CleanDesc", parent=styles["Normal"], alignment=1, spaceAfter=20),
        ))
    else:
        # --- PAGE 2+: Detailed Findings ---
        story.append(PageBreak())
        story.append(Paragraph("Detailed Findings", heading_style))
        story.append(Spacer(1, 10))

        SEVERITY_HEX = {
            "CRITICAL": "#dc2626",
            "HIGH": "#ea580c",
            "MEDIUM": "#d97706",
            "LOW": "#2563eb",
            "INFO": "#6b7280",
        }

        for f in findings:
            sev_hex = SEVERITY_HEX.get(f.severity, "#6b7280")

            # Severity badge + endpoint
            badge = f'<font color="{sev_hex}">[{f.severity}]</font>'
            story.append(Paragraph(
                f'{badge} <b>{f.method}</b> {_escape_xml(f.endpoint)}',
                ParagraphStyle("FindingHeader", parent=styles["Normal"], fontSize=11, spaceAfter=4),
            ))
            story.append(Paragraph(
                f'<b>{_escape_xml(f.title)}</b> (CVSS: {f.cvss_score})',
                ParagraphStyle("FindingTitle", parent=styles["Normal"], fontSize=10, spaceAfter=4),
            ))
            story.append(Paragraph(
                _escape_xml(f.description or ""),
                ParagraphStyle("FindingDesc", parent=styles["Normal"], fontSize=9, spaceAfter=4),
            ))

            if f.evidence:
                evidence_style = ParagraphStyle(
                    "Evidence",
                    parent=styles["Code"],
                    fontSize=8,
                    backColor=colors.HexColor("#f3f4f6"),
                    borderPadding=6,
                    spaceAfter=4,
                )
                story.append(Paragraph(f"Evidence: {_escape_xml(f.evidence[:500])}", evidence_style))

            story.append(Paragraph(
                f'<b>Remediation:</b> {_escape_xml(f.remediation)}',
                ParagraphStyle("Remediation", parent=styles["Normal"], fontSize=9, spaceAfter=12),
            ))
            story.append(Spacer(1, 6))

        # --- FINAL PAGE: Remediation Checklist ---
        story.append(PageBreak())
        story.append(Paragraph("Remediation Checklist", heading_style))
        story.append(Spacer(1, 10))

        # Group by vulnerability type, ordered by severity
        severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
        seen_types = {}
        for f in sorted(findings, key=lambda x: severity_order.get(x.severity, 5)):
            if f.vulnerability_type not in seen_types:
                seen_types[f.vulnerability_type] = (f.severity, f.remediation)

        for vuln_type, (severity, remediation) in seen_types.items():
            story.append(Paragraph(
                f'&#9744; <b>[{_escape_xml(severity)}] {_escape_xml(vuln_type)}:</b> {_escape_xml(remediation)}',
                ParagraphStyle("Checklist", parent=styles["Normal"], fontSize=9, spaceAfter=8),
            ))

    doc.build(story)
    return buffer.getvalue()


def _escape_xml(text):
    """Escape special XML chars for ReportLab Paragraph tags."""
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _risk_color(label):
    from reportlab.lib import colors
    return {
        "CRITICAL": colors.HexColor("#dc2626"),
        "HIGH": colors.HexColor("#ea580c"),
        "MEDIUM": colors.HexColor("#d97706"),
        "LOW": colors.HexColor("#2563eb"),
        "SAFE": colors.HexColor("#16a34a"),
    }.get(label, colors.grey)


def _severity_color(severity):
    from reportlab.lib import colors
    return {
        "CRITICAL": colors.HexColor("#dc2626"),
        "HIGH": colors.HexColor("#ea580c"),
        "MEDIUM": colors.HexColor("#d97706"),
        "LOW": colors.HexColor("#2563eb"),
        "INFO": colors.HexColor("#6b7280"),
    }.get(severity, colors.grey)
