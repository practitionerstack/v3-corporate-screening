import os
import bcrypt
import secrets
from typing import Optional, Dict

class AuthService:
    def __init__(self, db_service):
        self.db = db_service
        self._ensure_admin_user()

    def _ensure_admin_user(self):
        admin_username = os.getenv("ADMIN_USERNAME")
        admin_password = os.getenv("ADMIN_PASSWORD")
        if admin_username and admin_password:
            user = self.db.get_user(admin_username)
            if not user:
                hashed = self.hash_password(admin_password)
                self.db.create_user(admin_username, hashed, is_admin=True)

    def has_admin(self) -> bool:
        return self.db.has_any_user()

    def hash_password(self, password: str) -> str:
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def verify_password(self, password: str, hashed_password: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception:
            return False

    def setup_first_admin(self, username: str, password: str) -> bool:
        if self.has_admin():
            return False
        if not username or not password or len(password) < 6:
            return False
        hashed = self.hash_password(password)
        return self.db.create_user(username, hashed, is_admin=True)

    def authenticate_user(self, username: str, password: str) -> Optional[Dict]:
        user = self.db.get_user(username)
        if not user:
            return None
        if self.verify_password(password, user['password_hash']):
            session_token = secrets.token_hex(32)
            self.db.save_session(user['username'], session_token)
            return {
                "username": user['username'],
                "is_admin": bool(user['is_admin']),
                "session_token": session_token
            }
        return None

    def validate_session(self, username: str, session_token: str) -> bool:
        return self.db.validate_session(username, session_token)

    def logout(self, session_token: str):
        self.db.delete_session(session_token)
