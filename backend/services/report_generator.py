import io
import json
from datetime import datetime
from typing import Dict, Any
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.lib.enums import TA_CENTER, TA_LEFT

class ReportGenerator:
    """Generates professional PDF and JSON review reports."""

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
            fontSize=18,
            leading=22,
            textColor=colors.HexColor('#1E293B'),
            alignment=TA_LEFT
        )
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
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
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#0F172A'),
            spaceBefore=10,
            spaceAfter=5
        )
        body_style = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=8.5,
            leading=12,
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

        story.append(Paragraph("LEGAL OPERATIONS — LEASE AGREEMENT REVIEW REPORT", title_style))
        story.append(Paragraph(f"Track ID: PS05 | Document: {review_data.get('filename')} | Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", subtitle_style))
        story.append(Spacer(1, 8))

        disclaimer_text = (
            "<b>AI REVIEW — HUMAN DECISION REQUIRED</b><br/>"
            "This application is an AI-assisted document review tool. It flags and explains potential deviations "
            "but does not provide legal advice or automatically approve agreements. Final decisions must be made by a human reviewer."
        )
        disclaimer_table = Table([[Paragraph(disclaimer_text, disclaimer_style)]], colWidths=[540])
        disclaimer_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FEF2F2')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#F87171')),
            ('PADDING', (0, 0), (-1, -1), 7),
        ]))
        story.append(disclaimer_table)
        story.append(Spacer(1, 10))

        status = review_data.get("overall_status", "REVIEW REQUIRED")
        status_color = colors.HexColor('#059669') if status == "CLEAN" else colors.HexColor('#DC2626') if status == "HIGH PRIORITY REVIEW" else colors.HexColor('#D97706')

        metrics_data = [
            [
                Paragraph("<b>Overall Status:</b>", body_style),
                Paragraph(f"<b>{status}</b>", ParagraphStyle('St', parent=body_style, textColor=status_color)),
                Paragraph("<b>Total Clauses:</b>", body_style),
                Paragraph(str(review_data.get("total_clauses", 0)), body_style)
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
                Paragraph("<b>High/Critical Risk:</b>", body_style),
                Paragraph(str(review_data.get("high_risk_count", 0)), body_style)
            ]
        ]
        metrics_table = Table(metrics_data, colWidths=[120, 150, 130, 140])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#E2E8F0')),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('PADDING', (0, 0), (-1, -1), 4),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 10))

        story.append(Paragraph("Key Takeaways for Signers", heading_style))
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
                ('PADDING', (0, 0), (-1, -1), 5),
            ]))
            story.append(st_table)
        story.append(Spacer(1, 10))

        story.append(Paragraph("Clause-by-Clause Findings & Evidence Grounding", heading_style))
        findings = review_data.get("findings", [])
        
        for f in findings:
            f_type = f.get("finding_type", "MATCH")
            sev = f.get("severity", "LOW")
            
            f_color = "#059669" if f_type == "MATCH" else "#DC2626" if f_type == "DEVIATION" else "#D97706"
            quote_text = f.get('exact_quote', '')
            if not quote_text or f_type == "MISSING":
                quote_display = "<i>MISSING FROM AGREEMENT — No relevant clause found in document</i>"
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
                              f"<b>Recommended Action:</b> <i>{f.get('recommended_action')}</i>", body_style)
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

        story.append(Spacer(1, 8))
        story.append(Paragraph("Human Review Adjudication", heading_style))
        human_status = review_data.get("human_status", "PENDING_REVIEW")
        human_notes = review_data.get("human_notes", "No notes recorded.")
        reviewed_by = review_data.get("reviewed_by", "Pending Review")
        
        adjudication_data = [
            [Paragraph(f"<b>Human Status:</b> {human_status}", body_style), Paragraph(f"<b>Reviewer:</b> {reviewed_by}", body_style)],
            [Paragraph(f"<b>Reviewer Notes:</b><br/>{human_notes}", body_style), Paragraph("", body_style)]
        ]
        adj_table = Table(adjudication_data, colWidths=[270, 270])
        adj_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#CBD5E1')),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(adj_table)

        doc.build(story)
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes
