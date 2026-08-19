import os
import shutil
import tempfile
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
    # Check if running in Serverless environment (e.g. Vercel, AWS Lambda)
    is_serverless = bool(
        os.environ.get("VERCEL")
        or os.environ.get("VERCEL_ENV")
        or os.environ.get("AWS_LAMBDA_FUNCTION_NAME")
    )

    if is_serverless and not os.environ.get("DATABASE_PATH"):
        temp_dir = tempfile.gettempdir()
        db_path = os.path.join(temp_dir, "warehouse.db")
        os.makedirs(temp_dir, exist_ok=True)
        bundled_db = os.path.join(BASE_DIR, "warehouse.db")
        if not os.path.exists(db_path) and os.path.exists(bundled_db):
            try:
                shutil.copyfile(bundled_db, db_path)
            except Exception as e:
                print(f"[WarehouseIQ] Note copying bundled db: {e}")
    else:
        db_path = os.environ.get(
            "DATABASE_PATH",
            os.path.join(BASE_DIR, "warehouse.db")
        )

    # Normalize sqlite path for Windows / Linux
    clean_db_path = db_path.replace("\\", "/")
    DATABASE_URL = f"sqlite:///{clean_db_path}"

# Database engine
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    try:
        engine = create_engine(
            DATABASE_URL,
            pool_pre_ping=True,
            pool_recycle=300,
            pool_size=5,
            max_overflow=5,
            pool_timeout=10
        )
    except Exception as e:
        print(f"[WarehouseIQ] Engine creation note: {e}")
        temp_dir = tempfile.gettempdir()
        db_path = os.path.join(temp_dir, "warehouse.db")
        clean_db_path = db_path.replace("\\", "/")
        DATABASE_URL = f"sqlite:///{clean_db_path}"
        engine = create_engine(
            DATABASE_URL,
            connect_args={"check_same_thread": False}
        )

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


_db_initialized = False

def ensure_db_initialized():
    global _db_initialized
    if _db_initialized:
        return
    try:
        # CRITICAL: Import models first so all SQLAlchemy tables register into Base.metadata before create_all
        try:
            from . import models
        except (ImportError, ValueError):
            from backend import models

        Base.metadata.create_all(bind=engine)

        try:
            from .auth import seed_default_admin
        except (ImportError, ValueError):
            from backend.auth import seed_default_admin
        seed_default_admin()

        # Check if database needs demonstration seed data (e.g. freshly created on Railway / Vercel / Cloud)
        is_cloud_env = bool(
            os.environ.get("RAILWAY_ENVIRONMENT")
            or os.environ.get("RAILWAY_PROJECT_ID")
            or os.environ.get("VERCEL")
            or os.environ.get("VERCEL_ENV")
            or os.environ.get("RENDER")
        )
        if is_cloud_env:
            db = SessionLocal()
            try:
                try:
                    from .models import Order
                    from .seed_data import seed_database
                except (ImportError, ValueError):
                    from backend.models import Order
                    from backend.seed_data import seed_database

                if db.query(Order).count() == 0:
                    seed_database(db)
            except Exception as e:
                print(f"[WarehouseIQ] Auto-seed check note: {e}")
            finally:
                db.close()

        _db_initialized = True
    except Exception as e:
        print(f"[WarehouseIQ] ensure_db_initialized note: {e}")


def get_db():
    if not _db_initialized:
        ensure_db_initialized()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()