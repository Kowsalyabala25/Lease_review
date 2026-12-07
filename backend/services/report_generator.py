import io
import html
import json
from datetime import datetime
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.enums import TA_CENTER, TA_LEFT

class ReportGenerator:
    """Generates professional PDF and JSON review reports with risk scoring and audit trail."""

    @staticmethod
    def generate_json_report(review_data: Dict[str, Any]) -> str:
        return json.dumps(review_data, default=str, indent=2)

    @staticmethod
    def generate_pdf_report(review_data: Dict[str, Any]) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#1E293B'),
            alignment=TA_LEFT
        )
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor('#64748B'),
            alignment=TA_LEFT
        )
        disclaimer_style = ParagraphStyle(
            'Disclaimer',
            parent=styles['Normal'],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor('#991B1B'),
            alignment=TA_LEFT
        )
        heading_style = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=11.5,
            leading=15,
            textColor=colors.HexColor('#0F172A'),
            spaceBefore=8,
            spaceAfter=4
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor('#334155')
        )
        quote_style = ParagraphStyle(
            'EvidenceQuote',
            parent=styles['Normal'],
            fontSize=8,
            leading=11,
            textColor=colors.HexColor('#0F766E'),
            fontName="Helvetica-Oblique"
        )

        story = []

        # Title Header
        story.append(Paragraph("LEGAL OPERATIONS — LEASE AGREEMENT REVIEW REPORT", title_style))
        story.append(Paragraph(f"Track ID: PS05 | Document: {review_data.get('filename')} | Audit Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", subtitle_style))
        story.append(Spacer(1, 6))

        # Disclaimer Box
        disclaimer_text = (
            "<b>AI REVIEW — HUMAN DECISION REQUIRED</b><br/>"
            "This application is an AI-assisted document review tool. It flags and explains potential deviations "
            "but does not provide legal advice or automatically approve agreements. Final decisions must be made by a human reviewer."
        )
        disclaimer_table = Table([[Paragraph(disclaimer_text, disclaimer_style)]], colWidths=[540])
        disclaimer_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FEF2F2')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#F87171')),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        story.append(disclaimer_table)
        story.append(Spacer(1, 8))

        # Metrics & Risk Score Summary
        status = review_data.get("overall_status", "REVIEW REQUIRED")
        risk_score = review_data.get("risk_score", 0)
        risk_category = review_data.get("risk_category", "LOW")
        
        status_color = colors.HexColor('#059669') if status == "CLEAN" else colors.HexColor('#DC2626') if status == "HIGH PRIORITY REVIEW" else colors.HexColor('#D97706')
        risk_color = colors.HexColor('#DC2626') if risk_score >= 70 else colors.HexColor('#EA580C') if risk_score >= 45 else colors.HexColor('#D97706') if risk_score >= 20 else colors.HexColor('#059669')

        metrics_data = [
            [
                Paragraph("<b>Overall Status:</b>", body_style),
                Paragraph(f"<b>{status}</b>", ParagraphStyle('St', parent=body_style, textColor=status_color)),
                Paragraph("<b>Composite Risk Score:</b>", body_style),
                Paragraph(f"<b>{risk_score}/100 ({risk_category})</b>", ParagraphStyle('Rs', parent=body_style, textColor=risk_color))
            ],
            [
                Paragraph("<b>Matches:</b>", body_style),
                Paragraph(str(review_data.get("match_count", 0)), body_style),
                Paragraph("<b>Deviations:</b>", body_style),
                Paragraph(str(review_data.get("deviation_count", 0)), body_style)
            ],
            [
                Paragraph("<b>Missing Protections:</b>", body_style),
                Paragraph(str(review_data.get("missing_count", 0)), body_style),
                Paragraph("<b>High / Critical Risk:</b>", body_style),
                Paragraph(str(review_data.get("high_risk_count", 0)), body_style)
            ]
        ]
        metrics_table = Table(metrics_data, colWidths=[120, 150, 130, 140])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 8))

        # Category Risk Breakdown
        cat_scores = review_data.get("category_scores") or {}
        if cat_scores:
            story.append(Paragraph("Risk Score Heatmap by Category", heading_style))
            cat_rows = [[Paragraph("<b>Risk Category</b>", body_style), Paragraph("<b>Risk Points</b>", body_style)]]
            for cat_name, pts in cat_scores.items():
                cat_rows.append([Paragraph(str(cat_name), body_style), Paragraph(f"{pts} pts", body_style)])
            cat_table = Table(cat_rows, colWidths=[340, 200])
            cat_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E2E8F0')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(cat_table)
            story.append(Spacer(1, 8))

        # Signer Summary
        story.append(Paragraph("Essential Signer Takeaways (Plain Language Summary)", heading_style))
        signer_points = review_data.get("signer_summary", [])
        if signer_points:
            signer_rows = []
            for sp in signer_points:
                impact = sp.get("impact", "ATTENTION")
                imp_color = "#059669" if impact == "POSITIVE" else "#DC2626" if impact == "RISK" else "#D97706"
                signer_rows.append([
                    Paragraph(f"<font color='{imp_color}'><b>[{impact}]</b></font> <b>{sp.get('title')}</b> ({sp.get('category')})<br/>{sp.get('plain_summary')}", body_style)
                ])
            st_table = Table(signer_rows, colWidths=[540])
            st_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F1F5F9')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(st_table)
        story.append(Spacer(1, 8))

        # Company Standard vs Agreement Comparison Matrix
        matrix = review_data.get("comparison_matrix") or []
        if matrix:
            story.append(Paragraph("Company Standard vs Agreement Comparison Matrix", heading_style))
            m_rows = [[
                Paragraph("<b>Policy</b>", body_style),
                Paragraph("<b>Status</b>", body_style),
                Paragraph("<b>Company Standard</b>", body_style),
                Paragraph("<b>Agreement Position</b>", body_style),
            ]]
            for item in matrix:
                m_status = item.get("status", "MATCH")
                m_color = "#059669" if m_status == "MATCH" else "#DC2626" if m_status in ("DEVIATION", "PROHIBITED") else "#D97706"
                m_rows.append([
                    Paragraph(f"<b>{item.get('policy_name')}</b>", body_style),
                    Paragraph(f"<font color='{m_color}'><b>{m_status}</b></font>", body_style),
                    Paragraph(str(item.get("company_standard", "")), body_style),
                    Paragraph(str(item.get("agreement_position", "")), body_style),
                ])
            m_table = Table(m_rows, colWidths=[110, 75, 175, 180])
            m_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E2E8F0')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(m_table)
            story.append(Spacer(1, 8))

        # Detailed Findings Table with Evidence Grounding
        story.append(Paragraph("Clause-by-Clause Verified Findings & Grounding", heading_style))
        findings = review_data.get("findings", [])
        
        for f in findings:
            f_type = f.get("finding_type", "MATCH")
            sev = f.get("severity", "LOW")
            
            f_color = "#059669" if f_type == "MATCH" else "#DC2626" if f_type == "DEVIATION" else "#D97706"
            quote_text = f.get('exact_quote', '')
            if not quote_text or f_type == "MISSING":
                quote_display = "<i>MISSING FROM AGREEMENT — The agreement is completely silent on this protection. No relevant clause was found.</i>"
            else:
                page_info = f" (Page {f.get('page_number', 'N/A')})" if f.get('page_number') else ""
                quote_display = f"\"{quote_text}\"{page_info}"

            finding_content = [
                [
                    Paragraph(f"<font color='{f_color}'><b>[{f_type}]</b></font> <b>{f.get('clause_name')}</b> | Severity: <b>{sev}</b> | Category: {f.get('category')}", body_style)
                ],
                [
                    Paragraph(f"<b>Exact Evidence / Grounding:</b><br/>{quote_display}", quote_style)
                ],
                [
                    Paragraph(f"<b>Company Standard:</b> {f.get('company_standard')}<br/>"
                              f"<b>Agreement Position:</b> {f.get('agreement_position')}<br/>"
                              f"<b>Explanation:</b> {f.get('plain_explanation')}<br/>"
                              f"<b>Recommended Action:</b> <i>{f.get('recommended_action')}</i>"
                              + (f"<br/><b>Human Action:</b> {f.get('human_action')} ({f.get('resolved_by') or 'Reviewer'}) — {f.get('human_override_comment', '')}" if f.get('human_action') and f.get('human_action') != 'PENDING' else ""), body_style)
                ]
            ]
            f_table = Table(finding_content, colWidths=[540])
            f_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FFFFFF')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#F1F5F9')),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(KeepTogether([f_table, Spacer(1, 4)]))

        # Human Review Adjudication
        story.append(Spacer(1, 6))
        story.append(Paragraph("Human Review Adjudication & Audit Log", heading_style))
        human_status = review_data.get("human_status", "PENDING_REVIEW")
        human_notes = review_data.get("human_notes", "No notes recorded.")
        reviewed_by = review_data.get("reviewed_by", "Pending Review")
        
        adjudication_data = [
            [Paragraph(f"<b>Human Status:</b> {human_status}", body_style), Paragraph(f"<b>Reviewer:</b> {reviewed_by}", body_style)],
            [Paragraph(f"<b>Reviewer Notes & Justification:</b><br/>{human_notes}", body_style), Paragraph("", body_style)]
        ]
        adj_table = Table(adjudication_data, colWidths=[270, 270])
        adj_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(adj_table)

        audit_trail = review_data.get("audit_trail") or []
        if audit_trail:
            story.append(Spacer(1, 6))
            story.append(Paragraph("SQLite Audit Trail Timeline", heading_style))
            log_rows = [[
                Paragraph("<b>Timestamp</b>", body_style),
                Paragraph("<b>Action</b>", body_style),
                Paragraph("<b>Actor</b>", body_style),
                Paragraph("<b>Details</b>", body_style),
            ]]
            for log in audit_trail:
                details_str = html.escape(json.dumps(log.get("details", {})))
                log_rows.append([
                    Paragraph(html.escape(str(log.get("timestamp", ""))[:19]), body_style),
                    Paragraph(html.escape(str(log.get("action", ""))), body_style),
                    Paragraph(html.escape(str(log.get("performed_by", ""))), body_style),
                    Paragraph(details_str, body_style),
                ])
            log_table = Table(log_rows, colWidths=[95, 110, 125, 210])
            log_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E2E8F0')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(log_table)

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
