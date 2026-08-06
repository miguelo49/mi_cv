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


def _table_columns(conn, table: str) -> set[str]:
    return {
        row[1]
        for row in conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
    }


def _migrate_schema() -> None:
    """Add new columns and backfill multi-profile data on existing SQLite DBs."""
    with engine.connect() as conn:
        tables = {
            row[0]
            for row in conn.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }

        if "profiles" not in tables:
            conn.commit()
            return

        profile_cols = _table_columns(conn, "profiles")
        profile_new = {
            "display_name": "VARCHAR(100)",
            "is_active": "BOOLEAN",
            "full_name": "VARCHAR(200)",
            "email": "VARCHAR(200)",
            "phone": "VARCHAR(50)",
            "location": "VARCHAR(200)",
            "personal_notes": "TEXT",
        }
        for column, col_type in profile_new.items():
            if column not in profile_cols:
                conn.exec_driver_sql(
                    f"ALTER TABLE profiles ADD COLUMN {column} {col_type}"
                )

        if "generations" in tables:
            gen_cols = _table_columns(conn, "generations")
            if "profile_id" not in gen_cols:
                conn.exec_driver_sql(
                    "ALTER TABLE generations ADD COLUMN profile_id INTEGER"
                )

        # Ensure at least one profile exists and is active
        count = conn.exec_driver_sql("SELECT COUNT(*) FROM profiles").scalar()
        if count == 0:
            conn.exec_driver_sql(
                "INSERT INTO profiles (display_name, is_active) VALUES ('Principal', 1)"
            )
        else:
            # Backfill display_name
            conn.exec_driver_sql(
                """
                UPDATE profiles
                SET display_name = COALESCE(
                    NULLIF(TRIM(display_name), ''),
                    NULLIF(TRIM(full_name), ''),
                    'Principal'
                )
                WHERE display_name IS NULL OR TRIM(display_name) = ''
                """
            )
            active = conn.exec_driver_sql(
                "SELECT COUNT(*) FROM profiles WHERE is_active = 1"
            ).scalar()
            if not active:
                first_id = conn.exec_driver_sql(
                    "SELECT id FROM profiles ORDER BY id LIMIT 1"
                ).scalar()
                if first_id is not None:
                    conn.exec_driver_sql(
                        f"UPDATE profiles SET is_active = 1 WHERE id = {int(first_id)}"
                    )

        # Backfill generations.profile_id
        if "generations" in tables:
            active_id = conn.exec_driver_sql(
                "SELECT id FROM profiles WHERE is_active = 1 ORDER BY id LIMIT 1"
            ).scalar()
            if active_id is None:
                active_id = conn.exec_driver_sql(
                    "SELECT id FROM profiles ORDER BY id LIMIT 1"
                ).scalar()
            if active_id is not None:
                conn.exec_driver_sql(
                    f"UPDATE generations SET profile_id = {int(active_id)} "
                    "WHERE profile_id IS NULL"
                )

        conn.commit()


def init_db() -> None:
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _migrate_schema()
