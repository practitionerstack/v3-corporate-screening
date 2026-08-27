import io
from typing import Dict, Any, List
from datetime import datetime

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def draw_page_number(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#666666"))

        # Header
        self.drawString(36, 810, "Opportunity Hub CV Screener v3.0.0 — Corporate Evidence Audit Report")
        self.setStrokeColor(colors.HexColor("#1B365D"))
        self.setLineWidth(0.5)
        self.line(36, 804, 559, 804)

        # Footer
        self.line(36, 45, 559, 45)
        self.drawString(36, 30, "CONFIDENTIAL — For Internal Corporate Recruitment Use Only")
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(559, 30, page_str)
        self.restoreState()

class PDFReportGenerator:
    @classmethod
    def generate_report(cls, batch_info: Dict[str, Any], candidates: List[Dict[str, Any]], anonymize: bool = False) -> bytes:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()

        # Custom Corporate Typography Styles
        title_style = ParagraphStyle(
            'CorpTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#1B365D"),
            spaceAfter=6
        )

        subtitle_style = ParagraphStyle(
            'CorpSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=11,
            leading=14,
            textColor=colors.HexColor("#0076D6"),
            spaceAfter=15
        )

        h2_style = ParagraphStyle(
            'CorpH2',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#1B365D"),
            spaceBefore=12,
            spaceAfter=8
        )

        body_style = ParagraphStyle(
            'CorpBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#222222")
        )

        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9,
            leading=11,
            textColor=colors.white,
            alignment=1
        )

        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#222222")
        )

        elements = []

        # Header Title
        elements.append(Paragraph("Opportunity Hub CV Screener", title_style))
        elements.append(Paragraph("Corporate Candidate Ranking & Evidence Audit Report — v3.0.0", subtitle_style))

        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Executive Summary Box Table
        summary_data = [
            [Paragraph("<b>Date:</b>", body_style), Paragraph(date_str, body_style), Paragraph("<b>Batch ID:</b>", body_style), Paragraph(batch_info.get("batch_id", "BATCH-001"), body_style)],
            [Paragraph("<b>Candidates Evaluated:</b>", body_style), Paragraph(str(len(candidates)), body_style), Paragraph("<b>Engine Edition:</b>", body_style), Paragraph("Corporate v3.0", body_style)]
        ]
        sum_table = Table(summary_data, colWidths=[120, 140, 120, 140])
        sum_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor("#F4F6F9")),
            ('BOX', (0, 0), (-1, -1), 1, colors.HexColor("#D0D7DE")),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E5E9F0")),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(sum_table)
        elements.append(Spacer(1, 15))

        # Ranking Table
        elements.append(Paragraph("Executive Candidate Ranking", h2_style))

        rank_table_data = [[
            Paragraph("Rank", table_header_style),
            Paragraph("Candidate Name", table_header_style),
            Paragraph("Overall Score", table_header_style),
            Paragraph("Mandatory", table_header_style),
            Paragraph("Preferred", table_header_style),
            Paragraph("Match Tier", table_header_style),
            Paragraph("Knockout", table_header_style)
        ]]

        for cand in candidates:
            c_name = cand.get("display_name", cand.get("filename")) if anonymize else cand.get("parsed_data", {}).get("candidate_name", cand.get("filename"))
            eval_data = cand.get("evaluation_data", {})
            tier = cand.get("tier", "N/A")

            rank_table_data.append([
                Paragraph(str(cand.get("rank_order", 0)), table_cell_style),
                Paragraph(c_name, table_cell_style),
                Paragraph(f"<b>{cand.get('overall_score', 0.0)}%</b>", table_cell_style),
                Paragraph(f"{eval_data.get('mandatory_score', 0.0)}%", table_cell_style),
                Paragraph(f"{eval_data.get('preferred_score', 0.0)}%", table_cell_style),
                Paragraph(tier, table_cell_style),
                Paragraph("FAILED" if cand.get("knockout_failed") else "PASSED", table_cell_style)
            ])

        rank_table = Table(rank_table_data, repeatRows=1, colWidths=[35, 145, 75, 65, 65, 80, 58])
        rank_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1B365D")),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D7DE")),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAFAFA")]),
            ('PADDING', (0, 0), (-1, -1), 5),
        ]))
        elements.append(rank_table)
        elements.append(Spacer(1, 15))

        # Detailed Candidate Audits Section
        elements.append(Paragraph("Detailed Candidate Evidence Audits", h2_style))

        for cand in candidates:
            c_name = cand.get("display_name", cand.get("filename")) if anonymize else cand.get("parsed_data", {}).get("candidate_name", cand.get("filename"))
            eval_data = cand.get("evaluation_data", {})
            audit_items = eval_data.get("audit_items", [])

            cand_elements = []
            cand_elements.append(Paragraph(f"Rank #{cand.get('rank_order')} — {c_name} (Score: {cand.get('overall_score')}%)", ParagraphStyle('CandH', parent=h2_style, fontSize=11, spaceBefore=8)))
            cand_elements.append(Paragraph(f"<b>Recommendation:</b> {cand.get('recommendation')}", body_style))
            cand_elements.append(Spacer(1, 4))

            audit_table_data = [[
                Paragraph("ID", table_header_style),
                Paragraph("Requirement", table_header_style),
                Paragraph("Cat.", table_header_style),
                Paragraph("CV Evidence Excerpt", table_header_style),
                Paragraph("Evidence Level", table_header_style),
                Paragraph("Pts", table_header_style)
            ]]

            for item in audit_items:
                audit_table_data.append([
                    Paragraph(item.get("req_id", ""), table_cell_style),
                    Paragraph(item.get("requirement", ""), table_cell_style),
                    Paragraph(item.get("category", "")[:3], table_cell_style),
                    Paragraph(item.get("cv_evidence", ""), table_cell_style),
                    Paragraph(item.get("evidence_type", ""), table_cell_style),
                    Paragraph(str(item.get("points_earned", 0.0)), table_cell_style)
                ])

            aud_table = Table(audit_table_data, repeatRows=1, colWidths=[40, 110, 35, 218, 90, 30])
            aud_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#2C4D75")),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#D0D7DE")),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('PADDING', (0, 0), (-1, -1), 4),
            ]))

            cand_elements.append(aud_table)
            cand_elements.append(Spacer(1, 12))

            elements.append(KeepTogether(cand_elements))

        # Disclaimer
        disclaimer_text = "<b>HUMAN DECISION DISCLAIMER:</b> The screening result is an evidence-based decision-support output. It does not constitute an autonomous hiring decision. Candidate evidence is based on information extracted from the submitted CV. Absence of evidence in the CV should not automatically be interpreted as proof that the candidate lacks the capability."
        elements.append(Spacer(1, 15))
        elements.append(Paragraph(disclaimer_text, ParagraphStyle('Disc', parent=body_style, fontSize=8, leading=10, textColor=colors.HexColor("#666666"))))

        doc.build(elements, canvasmaker=NumberedCanvas)
        return buffer.getvalue()
