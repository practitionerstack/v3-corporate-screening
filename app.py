import streamlit as st
import os
import io
import time
import glob
from typing import List, Dict, Any

from config.settings import APP_TITLE, APP_VERSION, APP_EDITION, APP_SUBTITLE, DEFAULT_BATCH_SIZE
from services.db_service import DatabaseService
from services.auth_service import AuthService
from services.extraction_service import ExtractionService
from services.jd_service import JDService
from services.cv_service import CVService
from services.matching_engine import MatchingEngine
from services.ranking_service import RankingService
from reports.excel_report import ExcelReportGenerator
from reports.html_report import HTMLReportGenerator
from reports.pdf_report import PDFReportGenerator
from reports.report_protector import ReportProtector

st.set_page_config(
    page_title=f"{APP_TITLE} {APP_VERSION}",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Corporate CSS
st.markdown("""
<style>
    .main-header {
        color: #1B365D;
        font-family: 'Segoe UI', Roboto, Helvetica, sans-serif;
        font-weight: 700;
        margin-bottom: 0px;
    }
    .sub-header {
        color: #0076D6;
        font-family: 'Segoe UI', Roboto, Helvetica, sans-serif;
        font-weight: 600;
        font-size: 16px;
        margin-bottom: 25px;
    }
    .stButton>button {
        background-color: #1B365D;
        color: white;
        border-radius: 4px;
        font-weight: 600;
    }
    .metric-card {
        background-color: #F4F6F9;
        border-left: 4px solid #1B365D;
        padding: 15px;
        border-radius: 4px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_resource
def get_services():
    db = DatabaseService()
    auth = AuthService(db)
    return db, auth

db_service, auth_service = get_services()

# Session State Initialization
if "user" not in st.session_state:
    st.session_state.user = None
if "current_batch_id" not in st.session_state:
    st.session_state.current_batch_id = None
if "jd_requirements" not in st.session_state:
    st.session_state.jd_requirements = []
if "anonymize_mode" not in st.session_state:
    st.session_state.anonymize_mode = False

# -------------------------------------------------------------------
# AUTHENTICATION GUARD
# -------------------------------------------------------------------
if not st.session_state.user:
    st.markdown(f"<h1 class='main-header'>{APP_TITLE}</h1>", unsafe_allow_html=True)
    st.markdown(f"<div class='sub-header'>{APP_EDITION} ({APP_VERSION})</div>", unsafe_allow_html=True)

    if not auth_service.has_admin():
        st.info("👋 First-Run Setup: Create your Administrator Account")
        with st.form("setup_admin_form"):
            new_user = st.text_input("Admin Username")
            new_pass = st.text_input("Admin Password", type="password")
            confirm_pass = st.text_input("Confirm Password", type="password")
            submit_setup = st.form_submit_button("Initialize Admin Account")

            if submit_setup:
                if new_pass != confirm_pass:
                    st.error("Passwords do not match.")
                elif len(new_pass) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    if auth_service.setup_first_admin(new_user, new_pass):
                        st.success("Admin account created successfully! Please log in.")
                        st.rerun()
                    else:
                        st.error("Failed to create admin account.")
    else:
        st.subheader("Login to Access Corporate Screener")
        with st.form("login_form"):
            username = st.text_input("Username / Email")
            password = st.text_input("Password", type="password")
            login_submit = st.form_submit_button("Sign In")

            if login_submit:
                user_info = auth_service.authenticate_user(username, password)
                if user_info:
                    st.session_state.user = user_info
                    st.success(f"Welcome back, {username}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
    st.stop()

# -------------------------------------------------------------------
# AUTHENTICATED APPLICATION FRONTEND
# -------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"**User:** {st.session_state.user['username']}")
    st.markdown(f"**Version:** `{APP_VERSION}`")
    st.divider()

    st.subheader("⚙️ Screening Settings")
    st.session_state.anonymize_mode = st.toggle("Anonymized Screening Mode (`CAND-XXX`)", value=st.session_state.anonymize_mode)
    batch_size_setting = st.number_input("Configurable Batch Limit", min_value=10, max_value=200, value=DEFAULT_BATCH_SIZE)

    st.divider()
    if st.button("Sign Out"):
        auth_service.logout(st.session_state.user['session_token'])
        st.session_state.user = None
        st.rerun()

st.markdown(f"<h1 class='main-header'>{APP_TITLE}</h1>", unsafe_allow_html=True)
st.markdown(f"<div class='sub-header'>{APP_EDITION} — {APP_VERSION}</div>", unsafe_allow_html=True)

tab_jd, tab_screening, tab_reports = st.tabs(["1️⃣ Job Description & Criteria Review", "2️⃣ Candidate Batch Screening", "3️⃣ Audit & Export Reports"])

# -------------------------------------------------------------------
# TAB 1: JOB DESCRIPTION & HUMAN CRITERIA REVIEW
# -------------------------------------------------------------------
with tab_jd:
    st.subheader("Upload or Paste Job Description")
    jd_input_mode = st.radio("JD Input Method", ["Paste Text", "Upload File (PDF/DOCX/TXT)", "Use Lagos GMP Golden Fixture"], horizontal=True)

    jd_text = ""
    if jd_input_mode == "Paste Text":
        jd_text = st.text_area("Paste Job Description Text", height=200)
    elif jd_input_mode == "Upload File (PDF/DOCX/TXT)":
        uploaded_jd_file = st.file_uploader("Upload Job Description", type=["pdf", "docx", "txt"])
        if uploaded_jd_file:
            res = ExtractionService.extract_document(uploaded_jd_file.name, uploaded_jd_file.read())
            jd_text = res.get("extracted_text", "")
            if res["extraction_status"] != "SUCCESS":
                st.error(f"Error reading file: {res.get('error_reason')}")
    else:
        gmp_path = "tests/fixtures/lagos_gmp_jd.txt"
        if os.path.exists(gmp_path):
            with open(gmp_path, "r", encoding="utf-8") as f:
                jd_text = f.read()
            st.success("Loaded Golden Lagos General Medical Practitioner (GMP) Job Description Fixture.")

    if jd_text:
        if st.button("Extract Requirements & Analyze JD"):
            reqs = JDService.extract_requirements(jd_text)
            st.session_state.jd_requirements = reqs
            st.session_state.current_jd_text = jd_text
            st.success(f"Successfully extracted {len(reqs)} requirements from Job Description!")

    if st.session_state.jd_requirements:
        st.divider()
        st.subheader("📋 Recruiter Criteria Review & Approval (Human-in-the-Loop)")
        st.info("Inspect, modify weights, or reclassify mandatory knockouts before running candidate screening.")

        updated_reqs = []
        for idx, req in enumerate(st.session_state.jd_requirements):
            cols = st.columns([1, 4, 2, 2, 1])
            with cols[0]:
                st.write(f"`{req['id']}`")
            with cols[1]:
                req_name = st.text_input(f"Requirement Name #{idx+1}", value=req['name'], key=f"req_name_{idx}")
            with cols[2]:
                cat = st.selectbox("Category", ["REQUIRED", "PREFERRED", "KNOCKOUT"], index=["REQUIRED", "PREFERRED", "KNOCKOUT"].index(req['category']), key=f"req_cat_{idx}")
            with cols[3]:
                weight = st.number_input("Weight", min_value=1.0, max_value=10.0, value=float(req['weight']), key=f"req_w_{idx}")
            with cols[4]:
                remove = st.checkbox("Remove", key=f"req_del_{idx}")

            if not remove:
                updated_reqs.append({
                    "id": req['id'],
                    "name": req_name,
                    "normalized_name": JDService.normalize_term(req_name),
                    "category": cat,
                    "type": req['type'],
                    "weight": weight,
                    "source_section": req['source_section'],
                    "source_excerpt": req['source_excerpt']
                })

        if st.button("Approve Criteria Set"):
            st.session_state.jd_requirements = updated_reqs
            st.success("Screening Criteria Set Approved! Proceed to Tab 2 to upload candidate CVs.")

# -------------------------------------------------------------------
# TAB 2: CANDIDATE BATCH SCREENING
# -------------------------------------------------------------------
with tab_screening:
    st.subheader("Upload Candidate CV Documents")
    if not st.session_state.jd_requirements:
        st.warning("⚠️ Please extract and approve Job Description requirements in Tab 1 first.")
    else:
        input_type = st.radio("CV Source", ["Upload ZIP Archive or Multiple Files", "Use 50 Lagos GMP Synthetic CV Fixtures"], horizontal=True)

        files_to_process = []
        if input_type == "Upload ZIP Archive or Multiple Files":
            uploaded_files = st.file_uploader("Choose CV Files / ZIP Batch", type=["pdf", "docx", "txt", "zip"], accept_multiple_files=True)
            if uploaded_files:
                for uf in uploaded_files:
                    if uf.name.endswith(".zip"):
                        extracted, skipped = ExtractionService.unpack_zip(uf.read())
                        files_to_process.extend(extracted)
                        if skipped:
                            st.warning(f"Skipped {len(skipped)} unreadable files inside ZIP archive.")
                    else:
                        files_to_process.append({"filename": uf.name, "file_bytes": uf.read()})
        else:
            cv_dir = "tests/fixtures/cvs"
            if os.path.exists(cv_dir):
                file_list = sorted(glob.glob(os.path.join(cv_dir, "*")))
                for fpath in file_list:
                    bname = os.path.basename(fpath)
                    if bname.startswith("CAND_"):
                        with open(fpath, "rb") as f:
                            files_to_process.append({"filename": bname, "file_bytes": f.read()})
                st.info(f"Loaded {len(files_to_process)} synthetic candidate CV fixtures.")

        if files_to_process:
            st.write(f"**Total Files Ready for Batch Processing:** `{len(files_to_process)}` (Configured Batch Limit: `{batch_size_setting}`)")

            if st.button("🚀 Start Evidence Batch Screening"):
                batch_id = f"BATCH-{int(time.time())}"
                st.session_state.current_batch_id = batch_id
                db_service.create_batch(batch_id, getattr(st.session_state, "current_jd_text", ""), st.session_state.jd_requirements, len(files_to_process))

                progress_bar = st.progress(0)
                status_text = st.empty()

                processed_cands = []
                seen_hashes = set()
                processed_count = 0
                failed_count = 0
                duplicate_count = 0

                batch_target = files_to_process[:batch_size_setting]

                for i, file_info in enumerate(batch_target):
                    filename = file_info["filename"]
                    status_text.text(f"Processing candidate ({i+1}/{len(batch_target)}): {filename}...")

                    ext_res = ExtractionService.extract_document(filename, file_info["file_bytes"])

                    # Duplicate check
                    if ext_res["file_hash"] in seen_hashes:
                        duplicate_count += 1
                        ext_res["extraction_status"] = "DUPLICATE"
                        ext_res["error_reason"] = "SHA-256 Duplicate File Detected"
                    seen_hashes.add(ext_res["file_hash"])

                    if ext_res["extraction_status"] == "FAILED":
                        failed_count += 1
                        cand_entry = {
                            "candidate_id": f"CAND-{i+1:03d}",
                            "batch_id": batch_id,
                            "filename": filename,
                            "file_hash": ext_res["file_hash"],
                            "file_type": ext_res["file_type"],
                            "extraction_status": "FAILED",
                            "error_reason": ext_res["error_reason"],
                            "overall_score": 0.0,
                            "knockout_failed": True
                        }
                    else:
                        processed_count += 1
                        parsed_cv = CVService.parse_cv(ext_res["extracted_text"])
                        eval_res = MatchingEngine.evaluate_candidate(parsed_cv, st.session_state.jd_requirements)

                        cand_entry = {
                            "candidate_id": f"CAND-{i+1:03d}",
                            "batch_id": batch_id,
                            "filename": filename,
                            "file_hash": ext_res["file_hash"],
                            "file_type": ext_res["file_type"],
                            "extraction_status": ext_res["extraction_status"],
                            "error_reason": ext_res.get("error_reason"),
                            "parsed_data": parsed_cv,
                            "evaluation_data": eval_res,
                            "overall_score": eval_res["overall_score"],
                            "knockout_failed": eval_res["knockout_failed"]
                        }

                    db_service.save_candidate_result(cand_entry)
                    processed_cands.append(cand_entry)

                    # Update database progress incrementally
                    db_service.update_batch_progress(batch_id, processed_count, failed_count, duplicate_count, 'PROCESSING')
                    progress_bar.progress((i + 1) / len(batch_target))

                # Final ranking and status update
                ranked_cands = RankingService.rank_candidates(processed_cands)
                for c in ranked_cands:
                    db_service.save_candidate_result(c)

                db_service.update_batch_progress(batch_id, processed_count, failed_count, duplicate_count, 'COMPLETED')
                status_text.text("Batch Screening Complete!")
                st.success(f"Batch completed! Processed: {processed_count}, Failed: {failed_count}, Duplicates: {duplicate_count}.")

# -------------------------------------------------------------------
# TAB 3: AUDIT & EXPORT REPORTS
# -------------------------------------------------------------------
with tab_reports:
    if not st.session_state.current_batch_id:
        st.info("No active batch results. Please run batch screening in Tab 2.")
    else:
        batch_id = st.session_state.current_batch_id
        batch_info = db_service.get_batch(batch_id)
        candidates = db_service.get_batch_candidates(batch_id)

        st.subheader("Executive Candidate Ranking Dashboard")
        st.write(f"**Batch ID:** `{batch_id}` | **Anonymization Mode:** `{'ENABLED' if st.session_state.anonymize_mode else 'DISABLED'}`")

        # Format candidates for anonymization display
        display_candidates = []
        for idx, c in enumerate(candidates, start=1):
            if st.session_state.anonymize_mode:
                display_candidates.append(CVService.anonymize_cv_data(c, idx))
            else:
                c_copy = dict(c)
                c_copy["display_name"] = c.get("parsed_data", {}).get("candidate_name", c["filename"])
                display_candidates.append(c_copy)

        # Overview Metrics
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Candidates", len(candidates))
        col2.metric("Shortlisted Matches (≥65%)", len([c for c in candidates if c.get("overall_score", 0) >= 65 and not c.get("knockout_failed")]))
        col3.metric("Review Needed", len([c for c in candidates if 50 <= c.get("overall_score", 0) < 65 and not c.get("knockout_failed")]))
        col4.metric("Knockout Failures", len([c for c in candidates if c.get("knockout_failed")]))

        # Ranking Table Display
        st.markdown("### Ranking Table")
        table_rows = []
        for c in display_candidates:
            table_rows.append({
                "Rank": c.get("rank_order"),
                "Candidate": c.get("display_name"),
                "Overall Score": f"{c.get('overall_score')}%",
                "Tier": c.get("tier"),
                "Knockout": "FAILED" if c.get("knockout_failed") else "PASSED",
                "Recommendation": c.get("recommendation")
            })
        st.dataframe(table_rows, use_container_width=True)

        st.divider()
        st.subheader("🔍 Deep Candidate Audit Inspector")
        selected_cand_name = st.selectbox("Select Candidate to Inspect Evidence Trail", [c["display_name"] for c in display_candidates])
        selected_cand = next(c for c in display_candidates if c["display_name"] == selected_cand_name)

        st.write(f"#### Audit Breakdown: {selected_cand['display_name']}")
        eval_data = selected_cand.get("evaluation_data", {})
        st.write(f"**Overall Score:** `{selected_cand.get('overall_score')}%` | **Mandatory Score:** `{eval_data.get('mandatory_score')}%` | **Preferred Score:** `{eval_data.get('preferred_score')}%`")
        st.write(f"**Recommendation:** {selected_cand.get('recommendation')}")

        audit_items = eval_data.get("audit_items", [])
        if audit_items:
            st.dataframe(audit_items, use_container_width=True)

        st.divider()
        st.subheader("📥 Export Corporate Reports")

        st.markdown("#### Optional Report Protection (Password Protection)")
        protect_report = st.checkbox("Protect Report Export with Password")
        report_password = ""
        if protect_report:
            p1 = st.text_input("Report Export Password", type="password")
            p2 = st.text_input("Confirm Report Export Password", type="password")
            if p1 and p1 == p2:
                report_password = p1
                st.success("Report password confirmed.")
            elif p1 != p2:
                st.warning("Passwords do not match.")

        exp_col1, exp_col2, exp_col3, exp_col4 = st.columns(4)

        with exp_col1:
            excel_bytes = ExcelReportGenerator.generate_report(batch_info, display_candidates, anonymize=st.session_state.anonymize_mode)
            st.download_button("📊 Download Excel Report (.xlsx)", data=excel_bytes, file_name=f"Corporate_CV_Screening_{batch_id}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        with exp_col2:
            html_str = HTMLReportGenerator.generate_report(batch_info, display_candidates, anonymize=st.session_state.anonymize_mode)
            st.download_button("🌐 Download HTML Report (.html)", data=html_str.encode('utf-8'), file_name=f"Corporate_CV_Screening_{batch_id}.html", mime="text/html")

        with exp_col3:
            pdf_bytes = PDFReportGenerator.generate_report(batch_info, display_candidates, anonymize=st.session_state.anonymize_mode)
            if report_password:
                pdf_bytes = ReportProtector.encrypt_pdf(pdf_bytes, report_password)
            st.download_button("📄 Download PDF Report (.pdf)", data=pdf_bytes, file_name=f"Corporate_CV_Screening_{batch_id}.pdf", mime="application/pdf")

        with exp_col4:
            if protect_report and report_password:
                files_bundle = {
                    f"Corporate_CV_Screening_{batch_id}.xlsx": excel_bytes,
                    f"Corporate_CV_Screening_{batch_id}.html": html_str.encode('utf-8'),
                    f"Corporate_CV_Screening_{batch_id}.pdf": pdf_bytes
                }
                zip_bytes = ReportProtector.create_encrypted_zip_package(files_bundle, report_password)
                st.download_button("🔒 Download AES Encrypted ZIP Package", data=zip_bytes, file_name=f"Encrypted_Reports_{batch_id}.zip", mime="application/zip")
