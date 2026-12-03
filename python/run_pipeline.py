
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import re

from skypoints_connections import get_connection


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INBOUND_FOLDER = PROJECT_ROOT / "sample_data" / "inbound"

STAGE_NAME = "@SKYPOINTS_DB.STAGING.SKYPOINTS_INBOUND_STAGE"


def generate_batch_id():
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_id = uuid4().hex[:8].upper()

    return f"SKYPOINTS_{timestamp}_{unique_id}"


def discover_files():

    if not INBOUND_FOLDER.exists():
        raise FileNotFoundError(
            f"Inbound folder not found: {INBOUND_FOLDER}"
        )

    files = [
        path for path in INBOUND_FOLDER.iterdir()
        if path.is_file()
    ]

    member_files = [
        path for path in files
        if path.suffix.lower() == ".txt"
    ]

    redemption_files = [
        path for path in files
        if path.suffix.lower() == ".json"
    ]

    if len(member_files) != 1:
        raise ValueError(
            f"Expected exactly one member TXT file. "
            f"Found {len(member_files)}."
        )

    if len(redemption_files) != 1:
        raise ValueError(
            f"Expected exactly one redemption JSON file. "
            f"Found {len(redemption_files)}."
        )

    selected_files = member_files + redemption_files

    for file_path in selected_files:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", file_path.name):
            raise ValueError(
                f"Unsupported filename: {file_path.name}"
            )

    return member_files[0], redemption_files[0]


def upload_files(cursor, batch_id, files):

    batch_stage = f"{STAGE_NAME}/{batch_id}/"

    for file_path in files:

        print(f"Uploading {file_path.name}...")

        cursor.execute(
            f"""
            PUT '{file_path.as_uri()}'
            {batch_stage}
            AUTO_COMPRESS = FALSE
            OVERWRITE = FALSE
            """
        )

        for result in cursor.fetchall():
            print(result)

    print("All files uploaded successfully.")


def load_raw_tables(cursor, batch_id, member_file, redemption_file):

    sql_file = PROJECT_ROOT / "SQL" / "04_load_raw_tables.sql"

    if not sql_file.exists():
        raise FileNotFoundError(
            f"SQL file not found: {sql_file}"
        )

    sql_template = sql_file.read_text(encoding="utf-8")

    sql_script = (
        sql_template
        .replace("{{BATCH_ID}}", batch_id)
        .replace("{{MEMBER_FILE}}", member_file.name)
        .replace("{{REDEMPTION_FILE}}", redemption_file.name)
    )

    print("Loading files into Snowflake raw tables...")

    cursors = cursor.connection.execute_string(sql_script)

    for statement_cursor in cursors:
        if statement_cursor.description:
            print(statement_cursor.fetchall())

    print("Raw table loading completed.")


def run_pipeline():

    batch_id = generate_batch_id()

    print("=" * 55)
    print("SKYPOINTS DATA PIPELINE")
    print("=" * 55)
    print(f"Batch ID: {batch_id}")

    member_file, redemption_file = discover_files()

    print(f"Member file: {member_file.name}")
    print(f"Redemption file: {redemption_file.name}")

    conn = get_connection()
    cursor = conn.cursor()

    try:
        upload_files(
            cursor,
            batch_id,
            [member_file, redemption_file]
        )

        load_raw_tables(
            cursor,
            batch_id,
            member_file,
            redemption_file
        )

        print("=" * 55)
        print("RAW INGESTION COMPLETED SUCCESSFULLY")
        print(f"Batch ID: {batch_id}")
        print("=" * 55)

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    run_pipeline()
