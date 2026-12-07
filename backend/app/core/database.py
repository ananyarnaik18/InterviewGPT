from typing import Generator, Tuple
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from sqlalchemy import BigInteger, Integer, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# Use BIGINT on MySQL and INTEGER on SQLite (for isolated unit tests)
PKType = BigInteger().with_variant(Integer, "sqlite")


def _prepare_mysql_url_and_ssl(raw_url: str) -> Tuple[str, dict]:
    """Strip unsupported query-string SSL flags for PyMySQL and build connect_args cleanly."""
    parsed = urlparse(raw_url)
    query = parse_qs(parsed.query, keep_blank_values=True)
    connect_args: dict = {"connect_timeout": 8}

    ssl_requested = False
    for key in ("ssl", "ssl_mode", "ssl-mode", "sslmode"):
        if key in query:
            val = (query.pop(key)[0] or "").strip().lower()
            if val not in {"false", "0", "disabled", "disable"}:
                ssl_requested = True

    ssl_ca = query.pop("ssl_ca", [None])[0] or query.pop("ssl-ca", [None])[0]
    if ssl_ca:
        ssl_requested = True
        connect_args["ssl"] = {"ca": ssl_ca}
    elif ssl_requested or any(
        host_hint in (parsed.hostname or "").lower()
        for host_hint in ("aivencloud.com", "tidbcloud.com", "ondigitalocean.com", "psdb.cloud")
    ):
        connect_args["ssl"] = {"check_hostname": False}

    clean_query = urlencode(query, doseq=True)
    clean_url = urlunparse(parsed._replace(query=clean_query))
    return clean_url, connect_args


db_url = settings.DATABASE_URL
engine_kwargs = {"pool_pre_ping": True}

if db_url.startswith("mysql"):
    db_url, mysql_connect_args = _prepare_mysql_url_and_ssl(db_url)
    engine_kwargs["pool_recycle"] = 1800
    engine_kwargs["connect_args"] = mysql_connect_args
elif db_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(db_url, **engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
