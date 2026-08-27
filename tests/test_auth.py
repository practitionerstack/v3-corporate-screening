import pytest
import os
from services.auth_service import AuthService
from services.db_service import DatabaseService

def test_auth_workflow(tmp_path):
    db_path = str(tmp_path / "test_auth.db")
    db = DatabaseService(db_path)
    auth = AuthService(db)

    # Setup first admin
    assert not auth.has_admin()
    success = auth.setup_first_admin("admin", "SecurePassword123")
    assert success
    assert auth.has_admin()

    # Authenticate
    user_info = auth.authenticate_user("admin", "SecurePassword123")
    assert user_info is not None
    assert user_info["username"] == "admin"
    assert user_info["is_admin"]

    # Session validation
    token = user_info["session_token"]
    assert auth.validate_session("admin", token)

    # Logout
    auth.logout(token)
    assert not auth.validate_session("admin", token)
