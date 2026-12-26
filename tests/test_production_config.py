
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_app_with_environment(render: bool):
    env = os.environ.copy()

    env.update(
        {
            "RENDER": "true" if render else "false",
            "DATABASE_URL": (
                "postgresql+psycopg://test:test@localhost/test"
                if render
                else "sqlite:///./test.db"
            ),
            "SECRET_KEY": "test-secret-key-with-more-than-32-bytes",
            "CORS_ORIGINS": "https://frontend.example.com",
        }
    )

    return subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from app.main import app; "
                "print('DOCS:', app.docs_url); "
                "print('REDOC:', app.redoc_url); "
                "print('OPENAPI:', app.openapi_url); "
                "from starlette.middleware.cors import CORSMiddleware; "
                "middleware = next("
                "m for m in app.user_middleware "
                "if m.cls is CORSMiddleware"
                "); "
                "print('CORS:', middleware.kwargs['allow_origins'])"
            ),
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def test_local_environment_keeps_api_documentation_enabled():
    result = run_app_with_environment(render=False)

    assert result.returncode == 0, result.stderr
    assert "DOCS: /docs" in result.stdout
    assert "REDOC: /redoc" in result.stdout
    assert "OPENAPI: /openapi.json" in result.stdout


def test_render_environment_disables_api_documentation():
    result = run_app_with_environment(render=True)

    assert result.returncode == 0, result.stderr
    assert "DOCS: None" in result.stdout
    assert "REDOC: None" in result.stdout
    assert "OPENAPI: None" in result.stdout


def test_cors_origins_can_be_configured():
    settings = Settings(
        _env_file=None,
        database_url="sqlite:///./test.db",
        secret_key="test-secret-key-with-more-than-32-bytes",
        cors_origins="https://frontend.example.com",
    )

    assert settings.cors_origins == "https://frontend.example.com"


def test_default_cors_origins_are_local_frontend_origins():
    settings = Settings(
        _env_file=None,
        database_url="sqlite:///./test.db",
        secret_key="test-secret-key-with-more-than-32-bytes",
    )

    assert settings.cors_origins == (
        "http://localhost:5173,"
        "http://127.0.0.1:5173"
    )


def test_render_rejects_sqlite_database(monkeypatch):
    monkeypatch.setenv("RENDER", "true")

    with pytest.raises(ValidationError, match="Production requires PostgreSQL"):
        Settings(
            _env_file=None,
            database_url="sqlite:///./workforceiq.db",
            secret_key="test-secret-key-with-more-than-32-bytes",
        )


def test_settings_reject_secret_shorter_than_32_bytes():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="sqlite:///./test.db",
            secret_key="short-secret",
        )


def test_settings_require_secret_key():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_url="sqlite:///./test.db",
        )
