from typing import Dict, Any, List
from datetime import datetime

class HTMLReportGenerator:
    @classmethod
    def generate_report(cls, batch_info: Dict[str, Any], candidates: List[Dict[str, Any]], anonymize: bool = False) -> str:
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        reqs = batch_info.get("jd_requirements", [])

        candidate_rows = ""
        candidate_audits = ""

        for cand in candidates:
            c_name = cand.get("display_name", cand.get("filename")) if anonymize else cand.get("parsed_data", {}).get("candidate_name", cand.get("filename"))
            tier = cand.get("tier", "N/A")
            tier_color = cand.get("tier_color", "gray")
            ko_status = "FAILED" if cand.get("knockout_failed") else "PASSED"
            eval_data = cand.get("evaluation_data", {})
            audit_items = eval_data.get("audit_items", [])

            candidate_rows += f"""
            <tr>
                <td><strong>{cand.get('rank_order', 0)}</strong></td>
                <td>{c_name}</td>
                <td><strong>{cand.get('overall_score', 0.0)}%</strong></td>
                <td>{eval_data.get('mandatory_score', 0.0)}%</td>
                <td>{eval_data.get('preferred_score', 0.0)}%</td>
                <td><span class="badge badge-{tier_color}">{tier}</span></td>
                <td><span class="badge badge-{'danger' if cand.get('knockout_failed') else 'success'}">{ko_status}</span></td>
            </tr>
            """

            audit_rows = ""
            for item in audit_items:
                status_clr = "success" if item.get("status") in ["MET", "DIRECT"] else ("warning" if item.get("status") == "PARTIAL" else "secondary")
                audit_rows += f"""
                <tr>
                    <td><code>{item.get('req_id')}</code></td>
                    <td><strong>{item.get('requirement')}</strong></td>
                    <td><span class="badge badge-info">{item.get('category')}</span></td>
                    <td>{item.get('weight')}</td>
                    <td class="small-text">{item.get('cv_evidence')}</td>
                    <td><span class="badge badge-{status_clr}">{item.get('evidence_type')}</span></td>
                    <td><strong>{item.get('points_earned')}</strong></td>
                </tr>
                """

            candidate_audits += f"""
            <div class="card candidate-card">
                <div class="card-header">
                    <h3>Rank #{cand.get('rank_order')} - {c_name}</h3>
                    <div class="header-meta">
                        <span>Overall Score: <strong>{cand.get('overall_score')}%</strong></span> |
                        <span>Tier: <strong style="color: {tier_color};">{tier}</strong></span>
                    </div>
                </div>
                <div class="card-body">
                    <p><strong>Recommendation:</strong> {cand.get('recommendation')}</p>
                    <h4>Requirement Audit Trail</h4>
                    <table class="audit-table">
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Requirement</th>
                                <th>Category</th>
                                <th>Weight</th>
                                <th>CV Evidence</th>
                                <th>Evidence Level</th>
                                <th>Points</th>
                            </tr>
                        </thead>
                        <tbody>
                            {audit_rows}
                        </tbody>
                    </table>
                </div>
            </div>
            """

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Opportunity Hub Corporate CV Screening Report</title>
    <style>
        :root {{
            --primary: #1B365D;
            --primary-light: #2C4D75;
            --accent: #0076D6;
            --bg-gray: #F4F6F9;
            --border-color: #D0D7DE;
            --text-dark: #222222;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
            color: var(--text-dark);
            background-color: var(--bg-gray);
            margin: 0;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: #ffffff;
            padding: 40px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.08);
            border-radius: 8px;
        }}
        .header-bar {{
            border-bottom: 3px solid var(--primary);
            padding-bottom: 20px;
            margin-bottom: 30px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
        }}
        .header-bar h1 {{
            margin: 0;
            color: var(--primary);
            font-size: 26px;
        }}
        .header-bar .meta {{
            text-align: right;
            font-size: 13px;
            color: #666;
        }}
        .summary-box {{
            background: var(--bg-gray);
            border-left: 4px solid var(--primary);
            padding: 20px;
            border-radius: 4px;
            margin-bottom: 30px;
        }}
        .summary-box h2 {{
            margin-top: 0;
            color: var(--primary);
            font-size: 18px;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 25px;
            font-size: 14px;
        }}
        th, td {{
            padding: 10px 14px;
            text-align: left;
            border-bottom: 1px solid var(--border-color);
        }}
        th {{
            background-color: var(--primary-light);
            color: #ffffff;
            font-weight: 600;
        }}
        tr:nth-child(even) {{
            background-color: #FAFAFA;
        }}
        .badge {{
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 11px;
            font-weight: bold;
            display: inline-block;
        }}
        .badge-green, .badge-success {{ background: #E6F4EA; color: #137333; }}
        .badge-blue, .badge-info {{ background: #E8F0FE; color: #1A73E8; }}
        .badge-orange, .badge-warning {{ background: #FEF7E0; color: #B06000; }}
        .badge-red, .badge-danger {{ background: #FCE8E6; color: #C5221F; }}
        .badge-gray, .badge-secondary {{ background: #F1F3F4; color: #5F6368; }}

        .card {{
            border: 1px solid var(--border-color);
            border-radius: 6px;
            margin-bottom: 25px;
            background: #fff;
        }}
        .card-header {{
            background: var(--bg-gray);
            padding: 14px 20px;
            border-bottom: 1px solid var(--border-color);
            display: flex;
            justify-content: space-between;
            align-items: center;
        }}
        .card-header h3 {{
            margin: 0;
            font-size: 16px;
            color: var(--primary);
        }}
        .card-body {{
            padding: 20px;
        }}
        .audit-table {{
            font-size: 12px;
        }}
        .audit-table th {{
            background: #E5E9F0;
            color: var(--text-dark);
        }}
        .small-text {{
            font-size: 12px;
            color: #444;
        }}
        .disclaimer {{
            font-size: 12px;
            color: #666;
            border-top: 1px solid var(--border-color);
            padding-top: 15px;
            margin-top: 40px;
        }}
        @media print {{
            body {{ background: #fff; padding: 0; }}
            .container {{ box-shadow: none; padding: 0; max-width: 100%; }}
            .card {{ page-break-inside: avoid; }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header-bar">
            <div>
                <h1>Opportunity Hub CV Screener</h1>
                <div style="font-size: 14px; color: var(--accent); font-weight: bold;">Corporate Candidate Ranking & Evidence Audit Report</div>
            </div>
            <div class="meta">
                <div>Date: <strong>{date_str}</strong></div>
                <div>Engine Version: <strong>v3.0.0</strong></div>
                <div>Batch ID: <strong>{batch_info.get('batch_id', 'BATCH-001')}</strong></div>
            </div>
        </div>

        <div class="summary-box">
            <h2>Executive Summary</h2>
            <p>This report contains evidence-based screening results for <strong>{len(candidates)}</strong> evaluated candidates against <strong>{len(reqs)}</strong> job description criteria.</p>
        </div>

        <h2>Executive Candidate Ranking</h2>
        <table>
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Candidate Name</th>
                    <th>Overall Score</th>
                    <th>Mandatory Match</th>
                    <th>Preferred Match</th>
                    <th>Match Tier</th>
                    <th>Knockout Status</th>
                </tr>
            </thead>
            <tbody>
                {candidate_rows}
            </tbody>
        </table>

        <h2>Detailed Candidate Evidence Audits</h2>
        {candidate_audits}

        <div class="disclaimer">
            <p><strong>HUMAN DECISION DISCLAIMER:</strong> The screening result is an evidence-based decision-support output. It does not constitute an autonomous hiring decision. Candidate evidence is based on information extracted from the submitted CV. Absence of evidence in the CV should not automatically be interpreted as proof that the candidate lacks the capability.</p>
        </div>
    </div>
</body>
</html>
        """
        return html_content
