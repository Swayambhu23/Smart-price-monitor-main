from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
import threading

# ====================================
# DATABASE CONFIG
# ====================================
DATABASE_URL = "sqlite:///./price_monitor.db"

# Use StaticPool and disable echo mode for better performance
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
    pool_pre_ping=True  # Test connections before use
)

# Lock for thread-safe SQLite access
_sqlite_lock = threading.RLock()

# Enable WAL mode and optimize SQLite for performance
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA cache_size=10000")
    cursor.execute("PRAGMA temp_store=MEMORY")
    cursor.execute("PRAGMA query_only=0")
    cursor.close()

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False  # Don't expire objects after commit
)

Base = declarative_base()


# ====================================
# DB SESSION HELPER
# ====================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()