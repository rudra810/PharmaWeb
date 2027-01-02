from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import NullPool

from app.core.config import Settings, describe_database_target, get_settings, normalize_database_url
from app.core.database import build_engine_kwargs


def test_normalize_database_url_schemes_and_ssl():
    # postgres:// -> postgresql+psycopg:// with sslmode=require for remote Supabase pooler
    assert (
        normalize_database_url("postgres://postgres.abc:secret@aws-0-ap-south-1.pooler.supabase.com:6543/postgres")
        == "postgresql+psycopg://postgres.abc:secret@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=require"
    )
    # postgresql:// with quotes and whitespace
    assert (
        normalize_database_url('  "postgresql://postgres:secret@db.abc.supabase.co:5432/postgres"  ')
        == "postgresql+psycopg://postgres:secret@db.abc.supabase.co:5432/postgres?sslmode=require"
    )
    # postgresql+psycopg2:// normalized to psycopg3
    assert (
        normalize_database_url("postgresql+psycopg2://u:p@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=verify-full")
        == "postgresql+psycopg://u:p@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=verify-full"
    )
    # localhost Postgres does not force sslmode
    assert (
        normalize_database_url("postgresql://postgres:secret@127.0.0.1:5432/pharmaweb")
        == "postgresql+psycopg://postgres:secret@127.0.0.1:5432/pharmaweb"
    )
    # SQLite preserved
    assert normalize_database_url("sqlite:///./data/pharmaweb.db") == "sqlite:///./data/pharmaweb.db"


def test_normalize_database_url_invalid_does_not_leak_password():
    with pytest.raises(ValueError) as exc_info:
        normalize_database_url("postgresql://user:super_secret_pw[bad]@host:6543/db")
    assert "super_secret_pw" not in str(exc_info.value)
    assert "URL-encoded" in str(exc_info.value)


def test_describe_database_target_detects_supabase_transaction_pooler():
    url = normalize_database_url(
        "postgres://postgres.xyz:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
    )
    meta = describe_database_target(url)
    assert meta["dialect"] == "postgresql"
    assert meta["driver"] == "postgresql+psycopg"
    assert meta["port"] == 6543
    assert meta["sslmode"] == "require"
    assert meta["host_type"] == "supabase_pooler"
    assert meta["is_transaction_pooler"] is True


def test_build_engine_kwargs_serverless_nullpool_and_prepare_threshold(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    s = Settings(
        APP_ENV="production",
        DATABASE_URL=normalize_database_url(
            "postgres://postgres.xyz:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres"
        ),
    )
    kwargs = build_engine_kwargs(s)
    assert kwargs["poolclass"] is NullPool
    assert kwargs["connect_args"]["prepare_threshold"] is None
    assert kwargs["connect_args"]["connect_timeout"] == 10


def test_production_refuses_sqlite_fallback(monkeypatch):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_ENV", "production")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("APP_ENV", "production")
    get_settings.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="SQLite is not permitted in production"):
            get_settings()
    finally:
        get_settings.cache_clear()


def test_lifespan_skips_db_defaults_on_vercel_and_health_survives_db_outage(monkeypatch):
    import app.main as main_mod

    fake_settings = Settings(
        APP_ENV="production",
        DATABASE_URL="postgresql+psycopg://postgres.xyz:pw@aws-0-ap-south-1.pooler.supabase.com:6543/postgres?sslmode=require",
    )
    monkeypatch.setenv("VERCEL", "1")
    with (
        patch.object(main_mod, "settings", fake_settings),
        patch.object(main_mod, "ensure_system_defaults") as mock_defaults,
        patch.object(main_mod.engine, "connect", side_effect=OSError(16, "Device or resource busy")),
    ):
        with TestClient(main_mod.app) as client:
            mock_defaults.assert_not_called()

            # Liveness /health MUST still return 200 even when DB is down
            h = client.get("/health")
            assert h.status_code == 200
            assert h.json()["status"] == "ok"
            assert h.json()["database"] == "postgresql"
            assert h.json()["pool_mode"] == "null_pool"

            # Readiness /health/db reports 503 with redacted error (no password leaked)
            hdb = client.get("/health/db")
            assert hdb.status_code == 503
            body = hdb.json()
            assert body["status"] == "error"
            assert body["error_type"] == "OSError"
            assert "pw" not in str(body)

    # When DB responds cleanly, /health/db returns 200
    mock_conn = MagicMock()
    mock_conn.__enter__.return_value = mock_conn
    with (
        patch.object(main_mod, "settings", fake_settings),
        patch.object(main_mod.engine, "connect", return_value=mock_conn),
    ):
        with TestClient(main_mod.app) as client:
            hdb_ok = client.get("/health/db")
            assert hdb_ok.status_code == 200
            assert hdb_ok.json()["status"] == "ok"
