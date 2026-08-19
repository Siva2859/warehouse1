import os
import shutil
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATABASE_URL = (
    os.environ.get("DATABASE_URL")
    or os.environ.get("DATABASE_PUBLIC_URL")
)

# Railway / PostgreSQL URL normalization
if DATABASE_URL:
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgres://",
            "postgresql://",
            1
        )
else:
    # Check if running in a Serverless environment with read-only root filesystem (e.g. Vercel, AWS Lambda)
    is_serverless = bool(
        os.environ.get("VERCEL")
        or os.environ.get("VERCEL_ENV")
        or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
    )

    if is_serverless and not os.environ.get("DATABASE_PATH"):
        tmp_db_path = "/tmp/warehouse.db"
        bundled_db = os.path.join(BASE_DIR, "warehouse.db")
        if not os.path.exists(tmp_db_path) and os.path.exists(bundled_db):
            try:
                shutil.copyfile(bundled_db, tmp_db_path)
            except Exception as e:
                print(f"[WarehouseIQ] Note copying bundled db to /tmp: {e}")
        db_path = tmp_db_path
    else:
        db_path = os.environ.get(
            "DATABASE_PATH",
            os.path.join(BASE_DIR, "warehouse.db")
        )

    DATABASE_URL = f"sqlite:///{db_path}"

# Database engine
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,
        pool_recycle=300,
        pool_size=3,
        max_overflow=2,
        pool_timeout=10
    )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()