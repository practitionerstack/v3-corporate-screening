import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from typing import Dict, Any, List

class ExcelReportGenerator:
    DARK_NAVY = "1B365D"
    WHITE = "FFFFFF"
    LIGHT_GRAY = "F4F6F9"
    HEADER_GRAY = "E5E9F0"
    BORDER_GRAY = "D0D7DE"

    @classmethod
    def generate_report(cls, batch_info: Dict[str, Any], candidates: List[Dict[str, Any]], anonymize: bool = False) -> bytes:
        wb = openpyxl.Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        # Style definitions
        title_font = Font(name="Segoe UI", size=14, bold=True, color=cls.WHITE)
        header_font = Font(name="Segoe UI", size=10, bold=True, color=cls.WHITE)
        bold_font = Font(name="Segoe UI", size=10, bold=True)
        regular_font = Font(name="Segoe UI", size=10)

        title_fill = PatternFill(start_color=cls.DARK_NAVY, end_color=cls.DARK_NAVY, fill_type="solid")
        header_fill = PatternFill(start_color="2C4D75", end_color="2C4D75", fill_type="solid")
        alt_fill = PatternFill(start_color=cls.LIGHT_GRAY, end_color=cls.LIGHT_GRAY, fill_type="solid")

        thin_border = Border(
            left=Side(style='thin', color=cls.BORDER_GRAY),
            right=Side(style='thin', color=cls.BORDER_GRAY),
            top=Side(style='thin', color=cls.BORDER_GRAY),
            bottom=Side(style='thin', color=cls.BORDER_GRAY)
        )

        # -------------------------------------------------------------
        # SHEET 1: Executive Ranking
        # -------------------------------------------------------------
        ws1 = wb.create_sheet(title="Executive Ranking")
        ws1.views.sheetView[0].showGridLines = True

        # Header Title
        ws1.merge_cells("A1:H1")
        cell_t = ws1["A1"]
        cell_t.value = "OPPORTUNITY HUB CV SCREENER v3.0 - EXECUTIVE RANKING REPORT"
        cell_t.font = title_font
        cell_t.fill = title_fill
        cell_t.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws1.row_dimensions[1].height = 40

        headers1 = ["Rank", "Candidate Name", "Overall Score (%)", "Mandatory Match (%)", "Preferred Match (%)", "Match Tier", "Knockout Status", "Recommendation"]
        ws1.append([]) # Row 2 empty
        ws1.append(headers1) # Row 3
        ws1.row_dimensions[3].height = 25

        for col_num, h in enumerate(headers1, 1):
            c = ws1.cell(row=3, column=col_num)
            c.font = header_font
            c.fill = header_fill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for cand in candidates:
            c_name = cand.get("display_name", cand.get("filename")) if anonymize else cand.get("parsed_data", {}).get("candidate_name", cand.get("filename"))
            eval_data = cand.get("evaluation_data", {})
            row_data = [
                cand.get("rank_order", 0),
                c_name,
                cand.get("overall_score", 0.0),
                eval_data.get("mandatory_score", 0.0),
                eval_data.get("preferred_score", 0.0),
                cand.get("tier", "N/A"),
                "FAILED" if cand.get("knockout_failed") else "PASSED",
                cand.get("recommendation", "")
            ]
            ws1.append(row_data)

        # -------------------------------------------------------------
        # SHEET 2: Candidate Audit
        # -------------------------------------------------------------
        ws2 = wb.create_sheet(title="Candidate Audit")
        ws2.views.sheetView[0].showGridLines = True

        headers2 = ["Candidate", "Requirement ID", "Requirement Name", "Category", "Weight", "JD Excerpt", "CV Evidence", "Evidence Type", "Evidence Level", "Status", "Points Earned", "Confidence"]
        ws2.append(headers2)
        ws2.row_dimensions[1].height = 25

        for col_num, h in enumerate(headers2, 1):
            c = ws2.cell(row=1, column=col_num)
            c.font = header_font
            c.fill = header_fill
            c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        for cand in candidates:
            c_name = cand.get("display_name", cand.get("filename")) if anonymize else cand.get("parsed_data", {}).get("candidate_name", cand.get("filename"))
            eval_data = cand.get("evaluation_data", {})
            audit_items = eval_data.get("audit_items", [])
            for item in audit_items:
                ws2.append([
                    c_name,
                    item.get("req_id", ""),
                    item.get("requirement", ""),
                    item.get("category", ""),
                    item.get("weight", 0.0),
                    item.get("jd_source_excerpt", ""),
                    item.get("cv_evidence", ""),
                    item.get("evidence_type", ""),
                    item.get("evidence_level", ""),
                    item.get("status", ""),
                    item.get("points_earned", 0.0),
                    item.get("confidence", 0.0)
                ])

        # -------------------------------------------------------------
        # SHEET 3: JD Requirements
        # -------------------------------------------------------------
        ws3 = wb.create_sheet(title="JD Requirements")
        headers3 = ["Requirement ID", "Requirement Name", "Category", "Type", "Weight", "Source Section", "Source Excerpt"]
        ws3.append(headers3)
        for col_num, h in enumerate(headers3, 1):
            c = ws3.cell(row=1, column=col_num)
            c.font = header_font
            c.fill = header_fill
            c.alignment = Alignment(horizontal="center", vertical="center")

        reqs = batch_info.get("jd_requirements", [])
        for req in reqs:
            ws3.append([
                req.get("id", ""),
                req.get("name", ""),
                req.get("category", ""),
                req.get("type", ""),
                req.get("weight", 0.0),
                req.get("source_section", ""),
                req.get("source_excerpt", "")
            ])

        # -------------------------------------------------------------
        # SHEET 4: JD Diagnostics
        # -------------------------------------------------------------
        ws4 = wb.create_sheet(title="JD Diagnostics")
        headers4 = ["Diagnostic Metric", "Value", "Notes"]
        ws4.append(headers4)
        for col_num, h in enumerate(headers4, 1):
            c = ws4.cell(row=1, column=col_num)
            c.font = header_font
            c.fill = header_fill

        ws4.append(["Total Extracted Requirements", len(reqs), "Extracted from JD text"])
        ws4.append(["Required Requirements Count", len([r for r in reqs if r.get("category") == "REQUIRED"]), "Mandatory core criteria"])
        ws4.append(["Preferred Requirements Count", len([r for r in reqs if r.get("category") == "PREFERRED"]), "Desirable bonus criteria"])
        ws4.append(["Knockout Requirements Count", len([r for r in reqs if r.get("category") == "KNOCKOUT"]), "Strict mandatory knockouts"])

        # -------------------------------------------------------------
        # SHEET 5: Processing Issues
        # -------------------------------------------------------------
        ws5 = wb.create_sheet(title="Processing Issues")
        headers5 = ["Filename", "File Type", "Extraction Status", "Error / Flag Reason", "Scanned PDF Detected"]
        ws5.append(headers5)
        for col_num, h in enumerate(headers5, 1):
            c = ws5.cell(row=1, column=col_num)
            c.font = header_font
            c.fill = header_fill

        for cand in candidates:
            if cand.get("extraction_status") != "SUCCESS" or cand.get("error_reason"):
                ws5.append([
                    cand.get("filename"),
                    cand.get("file_type"),
                    cand.get("extraction_status"),
                    cand.get("error_reason", "None"),
                    "YES" if cand.get("parsed_data", {}).get("is_scanned_pdf") else "NO"
                ])

        # -------------------------------------------------------------
        # SHEET 6: Methodology
        # -------------------------------------------------------------
        ws6 = wb.create_sheet(title="Methodology")
        ws6.append(["Opportunity Hub CV Screener v3.0 - Scoring & Audit Methodology"])
        ws6.append([])
        ws6.append(["Principle", "Description"])
        ws6.append(["Traceable Evidence", "Every candidate score is traceable from JD requirement to CV text excerpt."])
        ws6.append(["Deterministic Baseline", "Base evaluation operates offline using transparent rules without paid AI dependency."])
        ws6.append(["Knockout Enforcement", "Candidates failing mandatory knockout requirements are flagged regardless of overall score."])

        # -------------------------------------------------------------
        # SHEET 7: Scoring Configuration
        # -------------------------------------------------------------
        ws7 = wb.create_sheet(title="Scoring Configuration")
        headers7 = ["Parameter", "Configured Value"]
        ws7.append(headers7)
        for col_num, h in enumerate(headers7, 1):
            c = ws7.cell(row=1, column=col_num)
            c.font = header_font
            c.fill = header_fill

        ws7.append(["Required Requirement Weight", 4.0])
        ws7.append(["Preferred Requirement Weight", 1.0])
        ws7.append(["Mandatory Score Weighting", "80%"])
        ws7.append(["Preferred Score Weighting", "20%"])
        ws7.append(["Strong Match Threshold", 80.0])
        ws7.append(["Good Match Threshold", 65.0])
        ws7.append(["Review Match Threshold", 50.0])

        # Apply formatting across sheets (autofilter, freeze panes, widths)
        for ws in wb.worksheets:
            if ws.max_row >= 1:
                # Add autofilter to header row
                header_row_idx = 3 if ws.title == "Executive Ranking" else 1
                if ws.max_row >= header_row_idx:
                    max_col_letter = get_column_letter(ws.max_column)
                    ws.auto_filter.ref = f"A{header_row_idx}:{max_col_letter}{ws.max_row}"
                    ws.freeze_panes = f"A{header_row_idx + 1}"

                # Adjust column widths and text wrapping
                for col in ws.columns:
                    max_len = 0
                    col_letter = get_column_letter(col[0].column)
                    for cell in col:
                        cell.font = regular_font
                        cell.border = thin_border
                        if cell.value:
                            val_str = str(cell.value)
                            max_len = max(max_len, len(val_str.split('\n')[0]))
                            if len(val_str) > 40:
                                cell.alignment = Alignment(wrap_text=True, vertical="top")
                    ws.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 50)

        stream = io.BytesIO()
        wb.save(stream)
        return stream.getvalue()
