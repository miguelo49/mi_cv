"""Database setup."""

from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DB_PATH

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _migrate_profile_columns() -> None:
    """Add new profile columns to existing SQLite databases."""
    new_columns = {
        "full_name": "VARCHAR(200)",
        "email": "VARCHAR(200)",
        "phone": "VARCHAR(50)",
        "location": "VARCHAR(200)",
        "personal_notes": "TEXT",
    }
    with engine.connect() as conn:
        existing = {
            row[1]
            for row in conn.exec_driver_sql("PRAGMA table_info(profiles)").fetchall()
        }
        for column, col_type in new_columns.items():
            if column not in existing:
                conn.exec_driver_sql(f"ALTER TABLE profiles ADD COLUMN {column} {col_type}")
        conn.commit()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_profile_columns()
