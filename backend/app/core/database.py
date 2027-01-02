from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import Settings, describe_database_target, get_settings


def build_engine_kwargs(settings: Settings) -> dict:
    """Build SQLAlchemy create_engine kwargs tuned for SQLite dev, long-lived Postgres, or Vercel serverless.

    For Vercel serverless + Supabase PostgreSQL:
    - Uses NullPool so connections are never held open across frozen serverless containers.
    - Disables psycopg3 automatic prepared statements (prepare_threshold=None) for
      Supabase Transaction Pooler (Supavisor / PgBouncer port 6543) compatibility.
    - Sets connect_timeout=10 so unreachable hosts fail quickly instead of hanging the invocation.
    """
    if settings.is_sqlite:
        return {
            "connect_args": {"check_same_thread": False},
            "pool_pre_ping": False,
            "future": True,
        }

    meta = describe_database_target(settings.DATABASE_URL)
    connect_args: dict = {
        "connect_timeout": 10,
        # Disable psycopg3 client-side prepared statements for Transaction Pooler (port 6543) safety
        "prepare_threshold": None,
    }
    if meta.get("host_type") in {"supabase_pooler", "supabase_direct", "remote"} and meta.get("sslmode") == "default":
        connect_args["sslmode"] = "require"

    if settings.is_vercel or meta.get("is_transaction_pooler"):
        return {
            "connect_args": connect_args,
            "poolclass": NullPool,
            "future": True,
        }

    return {
        "connect_args": connect_args,
        "pool_pre_ping": True,
        "pool_recycle": 300,
        "pool_size": 5,
        "max_overflow": 5,
        "future": True,
    }


settings = get_settings()
engine = create_engine(settings.DATABASE_URL, **build_engine_kwargs(settings))

if settings.is_sqlite:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
