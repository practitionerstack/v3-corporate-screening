import sqlite3
import json
import os
import time
from typing import Optional, List, Dict, Any

class DatabaseService:
    def __init__(self, db_path: str = "cv_screener_v3.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                session_token TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at REAL NOT NULL,
                FOREIGN KEY (username) REFERENCES users(username)
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS batches (
                batch_id TEXT PRIMARY KEY,
                jd_text TEXT NOT NULL,
                original_requirements TEXT NOT NULL,
                approved_requirements TEXT NOT NULL,
                status TEXT DEFAULT 'PROCESSING',
                total_files INTEGER DEFAULT 0,
                processed_files INTEGER DEFAULT 0,
                failed_files INTEGER DEFAULT 0,
                duplicate_files INTEGER DEFAULT 0,
                skipped_files INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS batch_items (
                item_id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_bytes BLOB,
                status TEXT DEFAULT 'PENDING',
                error_reason TEXT,
                original_file_hash TEXT,
                original_filename TEXT,
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS candidates (
                candidate_id TEXT PRIMARY KEY,
                batch_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                file_hash TEXT NOT NULL,
                file_type TEXT NOT NULL,
                extraction_status TEXT NOT NULL,
                error_reason TEXT,
                parsed_data TEXT,
                evaluation_data TEXT,
                overall_score REAL DEFAULT 0.0,
                knockout_failed INTEGER DEFAULT 0,
                rank_order INTEGER DEFAULT 0,
                is_duplicate INTEGER DEFAULT 0,
                duplicate_of TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (batch_id) REFERENCES batches(batch_id)
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS criteria_audit (
                audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT NOT NULL,
                version INTEGER DEFAULT 1,
                approved_by TEXT NOT NULL,
                criteria_json TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS processing_issues (
                issue_id INTEGER PRIMARY KEY AUTOINCREMENT,
                batch_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                issue_type TEXT NOT NULL,
                description TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """)

            conn.commit()

    def has_any_user(self) -> bool:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users")
            return cursor.fetchone()[0] > 0

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def create_user(self, username: str, password_hash: str, is_admin: bool = False) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, ?)",
                    (username, password_hash, 1 if is_admin else 0)
                )
                conn.commit()
                return True
        except sqlite3.IntegrityError:
            return False

    def save_session(self, username: str, session_token: str, expires_at: float):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO sessions (session_token, username, expires_at) VALUES (?, ?, ?)",
                (session_token, username, expires_at)
            )
            conn.commit()

    def validate_session(self, username: str, session_token: str) -> bool:
        now = time.time()
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT expires_at FROM sessions WHERE session_token = ? AND username = ?",
                (session_token, username)
            )
            row = cursor.fetchone()
            if not row:
                return False
            if row['expires_at'] < now:
                self.delete_session(session_token)
                return False
            return True

    def delete_session(self, session_token: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sessions WHERE session_token = ?", (session_token,))
            conn.commit()

    def create_batch(self, batch_id: str, jd_text: str, original_reqs: List[Dict[str, Any]], approved_reqs: List[Dict[str, Any]], total_files: int):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO batches (batch_id, jd_text, original_requirements, approved_requirements, total_files)
                   VALUES (?, ?, ?, ?, ?)""",
                (batch_id, jd_text, json.dumps(original_reqs), json.dumps(approved_reqs), total_files)
            )
            conn.commit()

    def create_batch_item(
        self,
        item_id: str,
        batch_id: str,
        filename: str,
        file_hash: str,
        file_type: str,
        file_bytes: bytes,
        status: str = 'PENDING',
        error_reason: Optional[str] = None,
        original_filename: Optional[str] = None
    ):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO batch_items
                   (item_id, batch_id, filename, file_hash, file_type, file_bytes, status, error_reason, original_filename)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (item_id, batch_id, filename, file_hash, file_type, file_bytes, status, error_reason, original_filename)
            )
            conn.commit()

    def get_pending_batch_items(self, batch_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM batch_items WHERE batch_id = ? AND status IN ('PENDING', 'DUPLICATE') ORDER BY item_id ASC LIMIT ?",
                (batch_id, limit)
            )
            return [dict(r) for r in cursor.fetchall()]

    def update_batch_item_status(self, item_id: str, status: str, error_reason: Optional[str] = None):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if error_reason:
                cursor.execute("UPDATE batch_items SET status = ?, error_reason = ? WHERE item_id = ?", (status, error_reason, item_id))
            else:
                cursor.execute("UPDATE batch_items SET status = ? WHERE item_id = ?", (status, item_id))
            conn.commit()

    def get_batch_item_counts(self, batch_id: str) -> Dict[str, int]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT status, COUNT(*) as cnt FROM batch_items WHERE batch_id = ? GROUP BY status", (batch_id,))
            rows = cursor.fetchall()
            return {r['status']: r['cnt'] for r in rows}

    def update_batch_progress(self, batch_id: str, processed: int, failed: int, duplicates: int, skipped: int, status: str = 'PROCESSING'):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE batches
                   SET processed_files = ?, failed_files = ?, duplicate_files = ?, skipped_files = ?, status = ?
                   WHERE batch_id = ?""",
                (processed, failed, duplicates, skipped, status, batch_id)
            )
            conn.commit()

    def get_batch(self, batch_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM batches WHERE batch_id = ?", (batch_id,))
            row = cursor.fetchone()
            if not row:
                return None
            data = dict(row)
            data['original_requirements'] = json.loads(data['original_requirements']) if data.get('original_requirements') else []
            data['approved_requirements'] = json.loads(data['approved_requirements']) if data.get('approved_requirements') else []
            data['jd_requirements'] = data['approved_requirements']
            return data

    def add_processing_issue(self, batch_id: str, filename: str, issue_type: str, description: str):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO processing_issues (batch_id, filename, issue_type, description) VALUES (?, ?, ?, ?)",
                (batch_id, filename, issue_type, description)
            )
            conn.commit()

    def get_processing_issues(self, batch_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM processing_issues WHERE batch_id = ?", (batch_id,))
            return [dict(r) for r in cursor.fetchall()]

    def save_candidate_result(self, candidate_data: Dict[str, Any]):
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO candidates
                   (candidate_id, batch_id, filename, file_hash, file_type, extraction_status, error_reason, parsed_data, evaluation_data, overall_score, knockout_failed, rank_order, is_duplicate, duplicate_of)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    candidate_data['candidate_id'],
                    candidate_data['batch_id'],
                    candidate_data['filename'],
                    candidate_data['file_hash'],
                    candidate_data['file_type'],
                    candidate_data['extraction_status'],
                    candidate_data.get('error_reason'),
                    json.dumps(candidate_data.get('parsed_data', {})),
                    json.dumps(candidate_data.get('evaluation_data', {})),
                    candidate_data.get('overall_score', 0.0),
                    1 if candidate_data.get('knockout_failed') else 0,
                    candidate_data.get('rank_order', 0),
                    1 if candidate_data.get('is_duplicate') else 0,
                    candidate_data.get('duplicate_of')
                )
            )
            conn.commit()

    def get_batch_candidates(self, batch_id: str, include_duplicates: bool = False) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cursor = conn.cursor()
            if include_duplicates:
                cursor.execute("SELECT * FROM candidates WHERE batch_id = ? ORDER BY rank_order ASC, overall_score DESC", (batch_id,))
            else:
                cursor.execute("SELECT * FROM candidates WHERE batch_id = ? AND is_duplicate = 0 ORDER BY rank_order ASC, overall_score DESC", (batch_id,))
            rows = cursor.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                if item['parsed_data']:
                    item['parsed_data'] = json.loads(item['parsed_data'])
                if item['evaluation_data']:
                    item['evaluation_data'] = json.loads(item['evaluation_data'])
                item['knockout_failed'] = bool(item['knockout_failed'])
                item['is_duplicate'] = bool(item['is_duplicate'])
                results.append(item)
            return results
