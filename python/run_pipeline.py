
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import re

from skypoints_connections import get_connection


# --------------------------------------------------
# PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
INBOUND_FOLDER = PROJECT_ROOT / "sample_data" / "inbound"

STAGE_NAME = "@SKYPOINTS_DB.STAGING.SKYPOINTS_INBOUND_STAGE"

SUPPORTED_COUNTRIES = ("IND", "USA", "PHIL", "CAN", "AU")


# --------------------------------------------------
# BATCH ID GENERATION
# --------------------------------------------------

def generate_batch_id():

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_id = uuid4().hex[:8].upper()

    return f"SKYPOINTS_{timestamp}_{unique_id}"


# --------------------------------------------------
# FILE DISCOVERY
# --------------------------------------------------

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


# --------------------------------------------------
# FILE UPLOAD
# --------------------------------------------------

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


# --------------------------------------------------
# BATCH AUDIT INITIALIZATION
# --------------------------------------------------

def start_batch_audit(cursor, batch_id, files):

    source_files = ",".join(file.name for file in files)

    cursor.execute(
        """
        INSERT INTO SKYPOINTS_DB.DWH.BATCH_LOG (
            BATCH_ID,
            SOURCE_FILE_NAME,
            BATCH_STATUS,
            START_TIME
        )
        VALUES (%s, %s, 'STARTED', CURRENT_TIMESTAMP())
        """,
        (batch_id, source_files)
    )

    print("Batch audit initialized.")


# --------------------------------------------------
# BATCH AUDIT UPDATE
# --------------------------------------------------

def update_batch_audit(
    cursor,
    batch_id,
    status,
    error_message=None
):

    cursor.execute(
        """
        UPDATE SKYPOINTS_DB.DWH.BATCH_LOG
        SET
            TOTAL_RECORDS = (
                SELECT
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.MEMBER_RAW
                     WHERE BATCH_ID = %s)
                    +
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.REDEMPTION_RAW
                     WHERE BATCH_ID = %s)
            ),

            VALID_RECORDS = (
                SELECT
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.MEMBER_STG
                     WHERE BATCH_ID = %s
                       AND IS_VALID = TRUE)
                    +
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.REDEMPTION_STG
                     WHERE BATCH_ID = %s
                       AND IS_VALID = TRUE)
            ),

            REJECTED_RECORDS = (
                SELECT
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.MEMBER_STG
                     WHERE BATCH_ID = %s
                       AND IS_VALID = FALSE)
                    +
                    (SELECT COUNT(*)
                     FROM SKYPOINTS_DB.STAGING.REDEMPTION_STG
                     WHERE BATCH_ID = %s
                       AND IS_VALID = FALSE)
            ),

            BATCH_STATUS = %s,
            END_TIME = CURRENT_TIMESTAMP(),
            ERROR_MESSAGE = %s

        WHERE BATCH_ID = %s
        """,
        (
            batch_id,
            batch_id,
            batch_id,
            batch_id,
            batch_id,
            batch_id,
            status,
            error_message,
            batch_id
        )
    )

    print(f"Batch audit updated: {status}")


# --------------------------------------------------
# SQL TEMPLATE EXECUTION
# --------------------------------------------------

def execute_batch_sql(cursor, sql_file, batch_id):

    if not sql_file.exists():
        raise FileNotFoundError(
            f"SQL file not found: {sql_file}"
        )

    sql_template = sql_file.read_text(encoding="utf-8")

    if "{{BATCH_ID}}" not in sql_template:
        raise ValueError(
            f"Batch ID placeholder missing in {sql_file.name}"
        )

    sql_script = sql_template.replace(
        "{{BATCH_ID}}",
        batch_id
    )

    if "{{BATCH_ID}}" in sql_script:
        raise ValueError(
            f"Batch ID placeholder was not replaced in {sql_file.name}"
        )

    cursors = cursor.connection.execute_string(sql_script)

    for statement_cursor in cursors:
        if statement_cursor.description:
            print(statement_cursor.fetchall())


# --------------------------------------------------
# RAW TABLE LOADING
# --------------------------------------------------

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


# --------------------------------------------------
# MEMBER STAGING TRANSFORMATION
# --------------------------------------------------

def transform_member_staging(cursor, batch_id):

    sql_file = PROJECT_ROOT / "SQL" / "06_transform_members.sql"

    print("Transforming member raw data into staging...")

    execute_batch_sql(cursor, sql_file, batch_id)

    cursor.execute(
        """
        SELECT
            COUNT(*),
            COUNT_IF(IS_VALID = TRUE),
            COUNT_IF(IS_VALID = FALSE)
        FROM SKYPOINTS_DB.STAGING.MEMBER_STG
        WHERE BATCH_ID = %s
        """,
        (batch_id,)
    )

    result = cursor.fetchone()

    print(f"Member staging records: {result[0]}")
    print(f"Valid member records: {result[1]}")
    print(f"Rejected member records: {result[2]}")


# --------------------------------------------------
# REDEMPTION STAGING TRANSFORMATION
# --------------------------------------------------

def transform_redemption_staging(cursor, batch_id):

    sql_file = PROJECT_ROOT / "SQL" / "22_load_redemption_stg.sql"

    print("Transforming redemption raw data into staging...")

    execute_batch_sql(cursor, sql_file, batch_id)

    cursor.execute(
        """
        SELECT
            COUNT(*),
            COUNT_IF(IS_VALID = TRUE),
            COUNT_IF(IS_VALID = FALSE)
        FROM SKYPOINTS_DB.STAGING.REDEMPTION_STG
        WHERE BATCH_ID = %s
        """,
        (batch_id,)
    )

    result = cursor.fetchone()

    print(f"Redemption staging records: {result[0]}")
    print(f"Valid redemption records: {result[1]}")
    print(f"Rejected redemption records: {result[2]}")


# --------------------------------------------------
# CAPTURE MEMBER CHANGES - SCRIPT 12
# --------------------------------------------------

def capture_member_changes(cursor, batch_id):

    sql_file = PROJECT_ROOT / "SQL" / "12_capture_member_changes.sql"

    print("Capturing member changes...")

    execute_batch_sql(cursor, sql_file, batch_id)

    print("Member change detection completed.")


# --------------------------------------------------
# MERGE MEMBER CHANGE LOG - SCRIPT 13
# --------------------------------------------------

def merge_member_change_log(cursor, batch_id):

    sql_file = PROJECT_ROOT / "SQL" / "13_merge_member_change_log.sql"

    print("Saving member changes into MEMBER_CHANGE_LOG...")

    execute_batch_sql(cursor, sql_file, batch_id)

    cursor.execute(
        """
        SELECT
            CHANGE_TYPE,
            COUNT(*)
        FROM SKYPOINTS_DB.DWH.MEMBER_CHANGE_LOG
        WHERE BATCH_ID = %s
        GROUP BY CHANGE_TYPE
        ORDER BY CHANGE_TYPE
        """,
        (batch_id,)
    )

    for result in cursor.fetchall():
        print(f"{result[0]}: {result[1]}")

    print("Member change log updated.")


# --------------------------------------------------
# MEMBER INTEGRATION - SCRIPT 08
# --------------------------------------------------

def merge_member_current(cursor, batch_id):

    sql_file = PROJECT_ROOT / "SQL" / "08_merge_member_current.sql"

    print("Merging members into MEMBER_CURRENT...")

    execute_batch_sql(cursor, sql_file, batch_id)

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM SKYPOINTS_DB.INTEGRATION.MEMBER_CURRENT
        WHERE BATCH_ID = %s
        """,
        (batch_id,)
    )

    result = cursor.fetchone()

    print(f"Members integrated in this batch: {result[0]}")


# --------------------------------------------------
# COUNTRY ROUTING VALIDATION
# --------------------------------------------------

def validate_country_routing(cursor, batch_id):

    print("Validating pending country changes...")

    cursor.execute(
        """
        SELECT
            C.MEMBER_ID,
            C.OLD_COUNTRY,
            C.NEW_COUNTRY,
            M.COUNTRY AS CURRENT_COUNTRY

        FROM SKYPOINTS_DB.DWH.MEMBER_CHANGE_LOG C

        LEFT JOIN SKYPOINTS_DB.INTEGRATION.MEMBER_CURRENT M
            ON C.MEMBER_ID = M.MEMBER_ID

        WHERE C.BATCH_ID = %s
          AND C.PROCESS_STATUS = 'PENDING'

          AND (
              C.NEW_COUNTRY IS NULL
              OR C.NEW_COUNTRY NOT IN ('IND', 'USA', 'PHIL', 'CAN', 'AU')
              OR M.MEMBER_ID IS NULL
              OR C.NEW_COUNTRY IS DISTINCT FROM M.COUNTRY
          )
        """,
        (batch_id,)
    )

    errors = cursor.fetchall()

    if errors:

        print("Country routing validation failed:")

        for error in errors:
            print(error)

        raise ValueError(
            f"Country routing stopped. "
            f"{len(errors)} invalid pending change(s) found."
        )

    print("Country routing validation passed.")


# --------------------------------------------------
# INCREMENTAL COUNTRY ROUTING - SCRIPT 14
# --------------------------------------------------

def route_members_by_country(cursor, batch_id):

    # Validate before executing the routing transaction
    validate_country_routing(cursor, batch_id)

    sql_file = (
        PROJECT_ROOT
        / "SQL"
        / "14_incremental_country_routing.sql"
    )

    print("Routing members into country-specific tables...")

    execute_batch_sql(cursor, sql_file, batch_id)

    # Verify that no pending events remain for this batch
    cursor.execute(
        """
        SELECT COUNT(*)
        FROM SKYPOINTS_DB.DWH.MEMBER_CHANGE_LOG
        WHERE BATCH_ID = %s
          AND PROCESS_STATUS = 'PENDING'
        """,
        (batch_id,)
    )

    pending_count = cursor.fetchone()[0]

    if pending_count > 0:
        raise RuntimeError(
            f"{pending_count} member change(s) remain pending."
        )

    print("Country routing completed successfully.")


# --------------------------------------------------
# REDEMPTION INTEGRATION - SCRIPT 24
# --------------------------------------------------

def merge_redemption_transactions(cursor, batch_id):

    sql_file = (
        PROJECT_ROOT
        / "SQL"
        / "24_merge_redemption_transactions.sql"
    )

    print("Merging redemption transactions...")

    execute_batch_sql(cursor, sql_file, batch_id)

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM SKYPOINTS_DB.INTEGRATION.REDEMPTION_TRANSACTIONS
        WHERE BATCH_ID = %s
        """,
        (batch_id,)
    )

    result = cursor.fetchone()

    print(f"Integrated redemption transactions: {result[0]}")


# --------------------------------------------------
# MAIN PIPELINE CONTROLLER
# --------------------------------------------------

def run_pipeline():

    batch_id = generate_batch_id()

    print("=" * 60)
    print("SKYPOINTS DATA PIPELINE")
    print("=" * 60)

    print(f"Batch ID: {batch_id}")

    member_file, redemption_file = discover_files()

    files = [member_file, redemption_file]

    print(f"Member file: {member_file.name}")
    print(f"Redemption file: {redemption_file.name}")

    conn = get_connection()
    cursor = conn.cursor()

    audit_started = False

    try:

        # 1. Initialize audit
        start_batch_audit(cursor, batch_id, files)
        conn.commit()
        audit_started = True

        # 2. Upload files
        upload_files(cursor, batch_id, files)

        # 3. Load raw tables
        load_raw_tables(
            cursor,
            batch_id,
            member_file,
            redemption_file
        )
        conn.commit()

        # 4. Member staging
        transform_member_staging(cursor, batch_id)
        conn.commit()

        # 5. Redemption staging
        transform_redemption_staging(cursor, batch_id)
        conn.commit()

        # 6. Capture changes BEFORE MEMBER_CURRENT is updated
        capture_member_changes(cursor, batch_id)

        # 7. Save changes in audit/change log
        merge_member_change_log(cursor, batch_id)
        conn.commit()

        # 8. Update central member master
        merge_member_current(cursor, batch_id)
        conn.commit()

        # 9. Validate and route country changes
        route_members_by_country(cursor, batch_id)
        conn.commit()

        # 10. Integrate redemption transactions
        merge_redemption_transactions(cursor, batch_id)
        conn.commit()

        # 11. Final batch audit
        update_batch_audit(
            cursor,
            batch_id,
            "COMPLETED"
        )
        conn.commit()

        print("=" * 60)
        print("SKYPOINTS PIPELINE COMPLETED SUCCESSFULLY")
        print(f"Batch ID: {batch_id}")
        print("=" * 60)

    except Exception as error:

        conn.rollback()

        if audit_started:

            try:
                update_batch_audit(
                    cursor,
                    batch_id,
                    "FAILED",
                    str(error)[:4000]
                )
                conn.commit()

            except Exception as audit_error:

                conn.rollback()

                print(
                    f"Could not update failure audit: {audit_error}"
                )

        print(f"Pipeline failed: {error}")

        raise

    finally:

        cursor.close()
        conn.close()


# --------------------------------------------------
# SCRIPT ENTRY POINT
# --------------------------------------------------

if __name__ == "__main__":
    run_pipeline()
