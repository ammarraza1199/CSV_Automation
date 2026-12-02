"""
Real Document Export Engine — generates genuine DOCX, XLSX, and CSV deliverables
for CSV qualification and regulatory inspections (FDA 21 CFR Part 11, GAMP 5).
"""
from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from app.models.project import Project
from app.models.requirement import Requirement
from app.models.risk import Risk
from app.models.test_case import TestCase
from app.models.execution import TestExecution
from app.models.deviation import Deviation
from app.models.part11 import Part11Finding, Part11Assessment
from app.services.storage import get_storage


class ExportEngine:
    """Generates authentic audit-ready deliverable packages in DOCX and XLSX."""

    @classmethod
    async def generate_export(
        cls,
        project: Project,
        export_type: str,
        export_format: str,
        data: dict,
    ) -> tuple[bytes, str, str]:
        """Generate binary file, return (bytes, filename, content_type)."""
        export_format = export_format.lower()
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        if export_type in ("requirements_register", "urs"):
            if export_format == "xlsx":
                content = cls._export_requirements_xlsx(project, data.get("requirements", []))
                return content, f"URS_{project.name}_{timestamp}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            else:
                content = cls._export_requirements_docx(project, data.get("requirements", []))
                return content, f"URS_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

        elif export_type in ("risk_assessment", "fmea"):
            if export_format == "docx":
                content = cls._export_risks_docx(project, data.get("risks", []))
                return content, f"FMEA_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            else:
                content = cls._export_risks_xlsx(project, data.get("risks", []))
                return content, f"FMEA_{project.name}_{timestamp}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        elif export_type in ("traceability_matrix", "rtm"):
            if export_format == "docx":
                content = cls._export_rtm_docx(project, data.get("rtm_entries", []))
                return content, f"RTM_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            else:
                content = cls._export_rtm_xlsx(project, data.get("rtm_entries", []))
                return content, f"RTM_{project.name}_{timestamp}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        elif export_type in ("test_protocol", "test_report"):
            content = cls._export_tests_docx(project, data.get("test_cases", []), data.get("executions", []))
            return content, f"TestProtocol_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

        elif export_type in ("part11_matrix", "part11_compliance"):
            if export_format == "xlsx":
                content = cls._export_part11_xlsx(project, data.get("assessment"), data.get("findings", []))
                return content, f"Part11_ComplianceMatrix_{project.name}_{timestamp}.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            else:
                content = cls._export_part11_docx(project, data.get("assessment"), data.get("findings", []))
                return content, f"Part11_ComplianceReport_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

        elif export_type == "audit_trail":
            content = cls._export_audit_csv(project, data.get("audit_events", []))
            return content, f"AuditTrail_{project.name}_{timestamp}.csv", "text/csv"

        else:
            # Default validation summary
            content = cls._export_validation_summary_docx(project, data)
            return content, f"VSR_{project.name}_{timestamp}.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    # ─── Requirements Exports ────────────────────────────────────────────────

    @staticmethod
    def _export_requirements_docx(project: Project, requirements: list[Requirement]) -> bytes:
        doc = Document()
        # Header / Title
        title = doc.add_heading("User Requirements Specification (URS)", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        meta_p = doc.add_paragraph()
        meta_p.add_run(f"Project: {project.name}\n").bold = True
        meta_p.add_run(f"Organization: {project.organization}\n")
        meta_p.add_run(f"System: {project.system_name or 'N/A'} (v{project.system_version or '1.0'})\n")
        meta_p.add_run(f"GxP Classification: {project.gxp_relevance}\n")
        meta_p.add_run(f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n")

        doc.add_heading("1. Document Control & Approval Baseline", level=1)
        p = doc.add_paragraph("This document represents the baseline User Requirements Specification governed under Computerized System Validation (CSV) life cycle procedures.")
        
        doc.add_heading("2. Requirements Register", level=1)
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = "Req ID"
        hdr_cells[1].text = "Statement"
        hdr_cells[2].text = "Category"
        hdr_cells[3].text = "Version"
        hdr_cells[4].text = "Status"

        for r in requirements:
            row_cells = table.add_row().cells
            row_cells[0].text = r.req_id
            row_cells[1].text = r.statement
            row_cells[2].text = r.category.replace("_", " ").title()
            row_cells[3].text = f"v{r.current_version}"
            row_cells[4].text = r.status.upper()

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    @staticmethod
    def _export_requirements_xlsx(project: Project, requirements: list[Requirement]) -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Requirements Register"

        headers = ["Requirement ID", "Statement", "Category", "Version", "Status", "AI Flag", "Source Document"]
        ws.append(headers)

        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill

        for r in requirements:
            ws.append([
                r.req_id,
                r.statement,
                r.category,
                r.current_version,
                r.status,
                "Yes" if r.is_ai_generated else "No",
                str(r.source_document_id or ""),
            ])

        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()

    # ─── Risk / FMEA Exports ─────────────────────────────────────────────────

    @staticmethod
    def _export_risks_xlsx(project: Project, risks: list[Risk]) -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "FMEA Risk Assessment"

        headers = [
            "Risk ID", "Failure Mode", "Cause", "Effect", "Severity (S)", "Occurrence (O)",
            "Detectability (D)", "RPN", "Initial Risk Level", "Current Controls", "Proposed Controls",
            "Post Risk Level", "Status"
        ]
        ws.append(headers)

        header_fill = PatternFill(start_color="0F766E", end_color="0F766E", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill

        for r in risks:
            pre = r.pre_mitigation_scores or {}
            s = pre.get("severity", 1)
            o = pre.get("occurrence", 1)
            d = pre.get("detectability", 1)
            rpn = s * o * d
            ws.append([
                r.risk_id,
                r.failure_mode,
                r.cause or "",
                r.effect or "",
                s,
                o,
                d,
                rpn,
                r.calculated_pre_risk_level or "Low",
                r.current_controls or "",
                r.proposed_controls or "",
                r.calculated_post_risk_level or "Low",
                r.status,
            ])

        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()

    @staticmethod
    def _export_risks_docx(project: Project, risks: list[Risk]) -> bytes:
        doc = Document()
        title = doc.add_heading("GxP / FMEA Risk Assessment Report", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        p = doc.add_paragraph(f"Project: {project.name} | GxP Relevance: {project.gxp_relevance}\n")
        table = doc.add_table(rows=1, cols=6)
        table.style = "Table Grid"
        hdrs = table.rows[0].cells
        hdrs[0].text = "Risk ID"
        hdrs[1].text = "Failure Mode"
        hdrs[2].text = "Cause & Effect"
        hdrs[3].text = "Risk Level"
        hdrs[4].text = "Mitigation Controls"
        hdrs[5].text = "Status"

        for r in risks:
            row = table.add_row().cells
            row[0].text = r.risk_id
            row[1].text = r.failure_mode
            row[2].text = f"Cause: {r.cause or 'N/A'}\nEffect: {r.effect or 'N/A'}"
            row[3].text = r.calculated_pre_risk_level or "Unassessed"
            row[4].text = r.proposed_controls or r.current_controls or "None"
            row[5].text = r.status.upper()

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    # ─── Traceability Matrix (RTM) Exports ───────────────────────────────────

    @staticmethod
    def _export_rtm_xlsx(project: Project, rtm_entries: list[dict]) -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Requirements Traceability Matrix"

        headers = [
            "Req ID", "URS Statement", "Category", "Req Status",
            "Linked Risk IDs", "Linked Test Cases", "Executions", "Evidence Count", "Deviations", "Coverage Status"
        ]
        ws.append(headers)

        header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill

        for e in rtm_entries:
            risk_ids = ", ".join(r.get("risk_id", "") for r in e.get("risks", []))
            test_ids = ", ".join(t.get("test_id", "") for t in e.get("test_cases", []))
            exec_statuses = ", ".join(f"{x.get('test_id')}:{x.get('status')}" for x in e.get("executions", []))
            dev_ids = ", ".join(d.get("deviation_id", "") for d in e.get("deviations", []))
            ws.append([
                e.get("req_id", ""),
                e.get("statement", ""),
                e.get("category", ""),
                e.get("requirement_status", ""),
                risk_ids or "None",
                test_ids or "None",
                exec_statuses or "None",
                len(e.get("evidence", [])),
                dev_ids or "None",
                "Fully Covered" if e.get("is_fully_covered") else "Pending Verification",
            ])

        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()

    @staticmethod
    def _export_rtm_docx(project: Project, rtm_entries: list[dict]) -> bytes:
        doc = Document()
        title = doc.add_heading("Requirements Traceability Matrix (RTM)", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f"Project: {project.name} | Organization: {project.organization}")
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        hdrs = table.rows[0].cells
        hdrs[0].text = "Req ID"
        hdrs[1].text = "Requirement Statement"
        hdrs[2].text = "Linked Risks"
        hdrs[3].text = "Verification Protocols"
        hdrs[4].text = "Coverage"

        for e in rtm_entries:
            row = table.add_row().cells
            row[0].text = e.get("req_id", "")
            row[1].text = e.get("statement", "")
            row[2].text = ", ".join(r.get("risk_id", "") for r in e.get("risks", [])) or "None"
            row[3].text = ", ".join(t.get("test_id", "") for t in e.get("test_cases", [])) or "None"
            row[4].text = "VERIFIED" if e.get("is_fully_covered") else "PARTIAL"

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    # ─── Tests & Executions Exports ──────────────────────────────────────────

    @staticmethod
    def _export_tests_docx(project: Project, test_cases: list[TestCase], executions: list[TestExecution]) -> bytes:
        doc = Document()
        title = doc.add_heading("Test Protocol & Execution Summary", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f"Project: {project.name}\nSystem Version: {project.system_version or '1.0'}\n")
        doc.add_heading("1. Authorized Verification Protocols", level=1)

        for tc in test_cases:
            p = doc.add_paragraph()
            p.add_run(f"Protocol: {tc.test_id} - {tc.title}\n").bold = True
            p.add_run(f"Type: {tc.test_type} | Version: v{tc.current_version} | Status: {tc.status.upper()}\n")
            p.add_run(f"Objective: {tc.objective or 'N/A'}\n")
            p.add_run(f"Preconditions: {tc.preconditions or 'None'}\n")

            if tc.steps:
                table = doc.add_table(rows=1, cols=4)
                table.style = "Table Grid"
                h = table.rows[0].cells
                h[0].text = "Step #"
                h[1].text = "Action / Instruction"
                h[2].text = "Expected Result"
                h[3].text = "Evidence Req."
                for s in tc.steps:
                    r = table.add_row().cells
                    r[0].text = str(s.get("step_number", ""))
                    r[1].text = s.get("action", "")
                    r[2].text = s.get("expected_result", "")
                    r[3].text = "Yes" if s.get("evidence_required") else "No"
            doc.add_paragraph()

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    # ─── Part 11 Compliance Matrix Exports ───────────────────────────────────

    @staticmethod
    def _export_part11_xlsx(project: Project, assessment: Part11Assessment | None, findings: list[Part11Finding]) -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Part 11 Compliance Matrix"

        headers = [
            "Finding ID", "21 CFR Clause", "Control ID", "Expected Control Requirement",
            "Observed Implementation Condition", "Compliance Status", "Severity", "Remediation Action"
        ]
        ws.append(headers)

        header_fill = PatternFill(start_color="312E81", end_color="312E81", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        for col_num in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_num)
            cell.font = header_font
            cell.fill = header_fill

        for f in findings:
            ws.append([
                f.finding_id,
                f.source_clause,
                f.control_id,
                f.expected_control,
                f.observed_condition,
                f.status,
                f.severity.upper(),
                f.recommended_remediation or "None",
            ])

        bio = io.BytesIO()
        wb.save(bio)
        return bio.getvalue()

    @staticmethod
    def _export_part11_docx(project: Project, assessment: Part11Assessment | None, findings: list[Part11Finding]) -> bytes:
        doc = Document()
        title = doc.add_heading("21 CFR Part 11 Compliance Assessment Report", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        meta = doc.add_paragraph()
        meta.add_run(f"Project: {project.name}\n").bold = True
        meta.add_run(f"System: {assessment.system_name if assessment else project.name}\n")
        meta.add_run(f"Assessment Version: v{assessment.assessment_version if assessment else 1}\n")
        meta.add_run(f"Intended Use: {assessment.intended_use if assessment else 'N/A'}\n")

        doc.add_heading("Compliance Evaluation Findings", level=1)
        table = doc.add_table(rows=1, cols=5)
        table.style = "Table Grid"
        h = table.rows[0].cells
        h[0].text = "Clause"
        h[1].text = "Requirement"
        h[2].text = "Observed Condition"
        h[3].text = "Status"
        h[4].text = "Severity"

        for f in findings:
            r = table.add_row().cells
            r[0].text = f.source_clause
            r[1].text = f.expected_control
            r[2].text = f.observed_condition
            r[3].text = f.status
            r[4].text = f.severity.upper()

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()

    # ─── Audit Trail CSV Export ──────────────────────────────────────────────

    @staticmethod
    def _export_audit_csv(project: Project, audit_events: list) -> bytes:
        output = io.StringIO()
        output.write("Timestamp,Event Type,Actor ID,Artifact Type,Artifact ID,Version,Description\n")
        for ev in audit_events:
            ts = ev.created_at.isoformat() if hasattr(ev, "created_at") and ev.created_at else ""
            ev_type = getattr(ev, "event_type", "")
            actor = str(getattr(ev, "actor_id", ""))
            art_type = getattr(ev, "artifact_type", "") or ""
            art_id = str(getattr(ev, "artifact_id", "") or "")
            ver = str(getattr(ev, "artifact_version", "") or "")
            desc = (getattr(ev, "description", "") or "").replace('"', '""')
            output.write(f'"{ts}","{ev_type}","{actor}","{art_type}","{art_id}","{ver}","{desc}"\n')
        return output.getvalue().encode("utf-8")

    # ─── Validation Summary Report (VSR) Export ──────────────────────────────

    @staticmethod
    def _export_validation_summary_docx(project: Project, data: dict) -> bytes:
        doc = Document()
        title = doc.add_heading("Validation Summary Report (VSR)", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f"Project: {project.name}\nOrganization: {project.organization}\nGxP Scope: {project.gxp_relevance}\n")
        doc.add_heading("1. Executive Summary", level=1)
        doc.add_paragraph("This Validation Summary Report synthesizes the CSV lifecycle activities, requirements verification, risk controls, protocol executions, and regulatory gap assessments for the system.")

        doc.add_heading("2. Deliverables Manifest", level=1)
        for k in ["requirements", "risks", "test_cases", "executions", "deviations"]:
            doc.add_paragraph(f"• Total {k.replace('_', ' ').title()}: {len(data.get(k, []))}")

        bio = io.BytesIO()
        doc.save(bio)
        return bio.getvalue()
