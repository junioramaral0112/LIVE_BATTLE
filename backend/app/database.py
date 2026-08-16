"""
Live Battle — Banco de dados.

SQLAlchemy 2.0. Desenvolvimento: SQLite (WAL + busy timeout).
Produção: basta trocar DATABASE_URL para PostgreSQL — mesma camada ORM.
"""
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import BACKEND_DIR, get_settings

settings = get_settings()


class Base(DeclarativeBase):
    pass


def _resolve_db_url(url: str) -> str:
    """Ancora caminhos SQLite relativos no diretório backend/ (pasta acima do pacote app)."""
    if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
        rel = url.removeprefix("sqlite:///")
        # ../storage/... resolve a partir de backend/ → D:\LiveBattle\storage\...
        # .as_posix() é obrigatório no Windows — backslashes quebram a URL do SQLite
        return f"sqlite:///{(BACKEND_DIR.parent / rel).resolve().as_posix()}"
    return url


_connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}
    # Garante que o diretório do banco existe (usa o caminho já resolvido)
    Path(_resolve_db_url(settings.DATABASE_URL).removeprefix("sqlite:///")).parent.mkdir(
        parents=True, exist_ok=True
    )

engine = create_engine(
    _resolve_db_url(settings.DATABASE_URL),
    connect_args=_connect_args,
    pool_pre_ping=True,
)

if settings.DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_connection, connection_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    """Dependency FastAPI: sessão de banco por request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
