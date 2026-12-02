"""
Unit and regression tests for Phase 1 critical security controls:
- TASK-P0-05: Production secret key validation
- TASK-P0-06: Storage path traversal prevention
"""
import pytest
from pathlib import Path
from app.core.config import Settings
from app.services.storage import LocalStorageBackend


def test_production_rejects_insecure_default_secret():
    """In production, using the known default secret raises RuntimeError."""
    with pytest.raises(RuntimeError) as exc_info:
        Settings(
            APP_ENV="production",
            APP_SECRET_KEY="local-dev-secret-key-genquantaa-csv-copilot-2026",
        )
    assert "FATAL STARTUP ERROR: Insecure default APP_SECRET_KEY detected" in str(exc_info.value)


def test_staging_rejects_insecure_default_secret():
    """In staging, using a known weak secret raises RuntimeError."""
    with pytest.raises(RuntimeError) as exc_info:
        Settings(
            APP_ENV="staging",
            APP_SECRET_KEY="changeme",
        )
    assert "FATAL STARTUP ERROR: Insecure default APP_SECRET_KEY detected" in str(exc_info.value)


def test_production_rejects_too_short_secret():
    """In production, secrets shorter than 32 characters are rejected."""
    with pytest.raises(RuntimeError) as exc_info:
        Settings(
            APP_ENV="production",
            APP_SECRET_KEY="short-secret-key-1234567890",
        )
    assert "too short" in str(exc_info.value)


def test_production_accepts_strong_secret():
    """In production, a 32+ character random secret is accepted."""
    strong_key = "a" * 32
    s = Settings(
        APP_ENV="production",
        APP_SECRET_KEY=strong_key,
    )
    assert s.APP_SECRET_KEY == strong_key


def test_development_permits_default_secret():
    """In development, the default secret key is permitted for developer convenience."""
    s = Settings(
        APP_ENV="development",
        APP_SECRET_KEY="local-dev-secret-key-genquantaa-csv-copilot-2026",
    )
    assert s.APP_ENV == "development"


def test_storage_path_traversal_double_dot_rejected(tmp_path):
    """Storage backend rejects keys attempting directory traversal via ../"""
    storage = LocalStorageBackend(str(tmp_path))
    with pytest.raises(ValueError) as exc_info:
        storage._full_path("../escaped.txt")
    assert "Security violation" in str(exc_info.value)
    assert "Path traversal rejected" in str(exc_info.value)


def test_storage_path_traversal_nested_escape_rejected(tmp_path):
    """Storage backend rejects keys attempting deep traversal."""
    storage = LocalStorageBackend(str(tmp_path))
    with pytest.raises(ValueError) as exc_info:
        storage._full_path("sub/dir/../../../../etc/passwd")
    assert "Security violation" in str(exc_info.value)


def test_storage_path_valid_key_accepted(tmp_path):
    """Valid relative paths inside root are properly resolved."""
    storage = LocalStorageBackend(str(tmp_path))
    resolved = storage._full_path("uploads/2026/test.pdf")
    assert resolved == (tmp_path / "uploads" / "2026" / "test.pdf").resolve()
