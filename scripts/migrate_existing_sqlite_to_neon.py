
"""
One-time, guarded migration of existing WorkForceIQ SQLite records to Neon.

Safety properties:
- Opens the SQLite source in read-only mode.
- Requires DATABASE_URL to target the expected Neon database.
- Requires the expected Alembic revision and all destination application tables to be empty.
- Checks source table counts against the inspected baseline (737 rows).
- Preserves primary keys and values; normalizes DateTime values to UTC and parses JSON.
- Inserts in foreign-key-safe order in one PostgreSQL transaction.
- Does not print record contents, credentials, or identifiers.
"""

from __future__ import annotations

import json
import os
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    JSON,
    MetaData,
    create_engine,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.engine import make_url


EXPECTED_ALEMBIC_REVISION = "fe3ead3f9931"
EXPECTED_TOTAL_ROWS = 737

# Baseline captured during the read-only inspection of workforceiq.db.
EXPECTED_SOURCE_COUNTS = {
    "allocations": 6,
    "assistant_inquiry_contexts": 83,
    "audit_events": 104,
    "certifications": 0,
    "employee_skills": 0,
    "employees": 150,
    "permissions": 12,
    "projects": 8,
    "recommendations": 310,
    "role_permissions": 39,
    "roles": 5,
    "skills": 2,
    "staffing_requirement_certifications": 0,
    "staffing_requirement_skills": 0,
    "staffing_requirements": 16,
    "users": 2,
}

# Parent records precede dependent records. This order respects the known
# foreign-key relationships, including users referenced by audit/context rows.
MIGRATION_ORDER = [
    "roles",
    "permissions",
    "employees",
    "projects",
    "skills",
    "role_permissions",
    "staffing_requirements",
    "users",
    "employee_skills",
    "certifications",
    "staffing_requirement_skills",
    "staffing_requirement_certifications",
    "allocations",
    "recommendations",
    "audit_events",
    "assistant_inquiry_contexts",
]


def abort(message: str) -> None:
    print(f"ABORTED: {message}")
    raise SystemExit(1)


def open_source_read_only(source_path: Path) -> sqlite3.Connection:
    encoded_path = quote(source_path.as_posix(), safe="/:")
    return sqlite3.connect(f"file:{encoded_path}?mode=ro", uri=True)


def normalize_value(value, column_type):
    if value is None:
        return None

    if isinstance(column_type, DateTime):
        if isinstance(value, datetime):
            parsed = value
        else:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))

        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    if isinstance(column_type, Date):
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        return date.fromisoformat(str(value))

    if isinstance(column_type, JSON):
        if isinstance(value, str):
            return json.loads(value)
        return value

    if isinstance(column_type, Boolean):
        return bool(value)

    return value


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    source_path = project_root / "workforceiq.db"

    if not source_path.is_file():
        abort("The expected project-root SQLite database was not found.")

    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        abort("DATABASE_URL is not set in this PowerShell session.")

    try:
        destination_url = make_url(database_url)

        # Ensure PostgreSQL uses psycopg 3.
        if destination_url.drivername == "postgresql":
            destination_url = destination_url.set(
                drivername="postgresql+psycopg"
            )

        database_url = destination_url.render_as_string(
            hide_password=False
        )

    except Exception:
        abort("DATABASE_URL could not be parsed.")

    # Restrict the script to the Neon project/database inspected for this task.
    if (
        destination_url.get_backend_name() != "postgresql"
        or destination_url.drivername != "postgresql+psycopg"
        or not destination_url.host
        or not destination_url.host.endswith(".neon.tech")
        or destination_url.database != "neondb"
    ):
        abort("DATABASE_URL does not identify the expected Neon PostgreSQL database.")

    source = None
    destination_engine = None

    try:
        source = open_source_read_only(source_path)
        source.row_factory = sqlite3.Row

        source_tables = {
            row["name"]
            for row in source.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

        missing_source_tables = set(MIGRATION_ORDER) - source_tables
        if missing_source_tables:
            abort("One or more expected source tables are missing.")

        source_counts = {}
        for table_name in MIGRATION_ORDER:
            count = source.execute(
                f'SELECT COUNT(*) FROM "{table_name}"'
            ).fetchone()[0]
            source_counts[table_name] = count

        if source_counts != EXPECTED_SOURCE_COUNTS:
            abort(
                "SQLite row counts differ from the inspected baseline. "
                "No destination writes were attempted."
            )

        if sum(source_counts.values()) != EXPECTED_TOTAL_ROWS:
            abort("The source total does not match the expected 737 records.")

        destination_engine = create_engine(
            database_url,
            pool_pre_ping=True,
        )

        inspector = inspect(destination_engine)
        destination_tables = set(inspector.get_table_names())

        missing_destination_tables = set(MIGRATION_ORDER) - destination_tables
        if missing_destination_tables:
            abort("One or more expected Neon application tables are missing.")

        metadata = MetaData()
        metadata.reflect(bind=destination_engine, only=MIGRATION_ORDER)

        # Confirm each table has a primary key and source/destination columns match.
        for table_name in MIGRATION_ORDER:
            table = metadata.tables[table_name]

            if not table.primary_key or len(table.primary_key.columns) != 1:
                abort(
                    "A destination table does not have the expected "
                    "single-column primary key."
                )

            source_columns = {
                row["name"]
                for row in source.execute(
                    f'PRAGMA table_info("{table_name}")'
                ).fetchall()
            }

            destination_columns = set(table.columns.keys())

            if source_columns != destination_columns:
                abort(
                    "Source and destination columns differ "
                    "for at least one table."
                )

        with destination_engine.begin() as connection:
            revision = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one_or_none()

            if revision != EXPECTED_ALEMBIC_REVISION:
                abort(
                    "Neon Alembic revision is not the expected migration head."
                )

            # Refuse to merge with or overwrite any existing application records.
            for table_name in MIGRATION_ORDER:
                table = metadata.tables[table_name]

                existing_count = connection.execute(
                    select(func.count()).select_from(table)
                ).scalar_one()

                if existing_count != 0:
                    abort(
                        "At least one Neon application table is non-empty. "
                        "No records were inserted."
                    )

            inserted_counts = {}

            for table_name in MIGRATION_ORDER:
                table = metadata.tables[table_name]

                source_rows = source.execute(
                    f'SELECT * FROM "{table_name}"'
                ).fetchall()

                rows_to_insert = []

                for source_row in source_rows:
                    row_values = dict(source_row)

                    normalized = {
                        column.name: normalize_value(
                            row_values[column.name],
                            column.type,
                        )
                        for column in table.columns
                    }

                    rows_to_insert.append(normalized)

                if rows_to_insert:
                    # Small batches avoid oversized statements while retaining
                    # one transaction for the complete migration.
                    for start in range(0, len(rows_to_insert), 100):
                        connection.execute(
                            table.insert(),
                            rows_to_insert[start : start + 100],
                        )

                inserted_counts[table_name] = len(rows_to_insert)

            # Verify row counts before the transaction is allowed to commit.
            for table_name in MIGRATION_ORDER:
                table = metadata.tables[table_name]

                actual_count = connection.execute(
                    select(func.count()).select_from(table)
                ).scalar_one()

                if actual_count != source_counts[table_name]:
                    raise RuntimeError(
                        "Post-insert row-count verification failed."
                    )

        print("Migration committed successfully.")
        print(f"Source database: {source_path.name} (read-only)")
        print(f"Total records transferred: {sum(inserted_counts.values())}")
        print("Per-table transferred counts:")

        for table_name in MIGRATION_ORDER:
            print(f"  {table_name}: {inserted_counts[table_name]}")

        return 0

    except SystemExit:
        raise

    except Exception as exc:
        # The destination transaction rolls back automatically on failure.
        # Do not print exception text because drivers can include connection data.
        print(
            "MIGRATION FAILED: destination transaction was rolled back "
            f"(error type: {type(exc).__name__})."
        )
        return 1

    finally:
        if source is not None:
            source.close()

        if destination_engine is not None:
            destination_engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
