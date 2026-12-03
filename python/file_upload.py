
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

from skypoints_connections import get_connection


def generate_batch_id():
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    unique_id = uuid4().hex[:8].upper()

    return f"SKYPOINTS_{timestamp}_{unique_id}"


def discover_files():
    project_root = Path(__file__).resolve().parent.parent
    inbound_folder = project_root / "sample_data" / "inbound"

    if not inbound_folder.exists():
        raise FileNotFoundError(
            f"Inbound folder not found: {inbound_folder}"
        )

    files = sorted(
        list(inbound_folder.glob("*.txt"))
        + list(inbound_folder.glob("*.json"))
    )

    if not files:
        raise FileNotFoundError(
            f"No TXT or JSON files found in {inbound_folder}"
        )

    return files


def upload_files():
    batch_id = generate_batch_id()
    files = discover_files()

    stage_name = "@SKYPOINTS_DB.STAGING.SKYPOINTS_INBOUND_STAGE"

    conn = get_connection()
    cursor = conn.cursor()

    uploaded_files = []

    try:
        print(f"Starting batch: {batch_id}")

        for file_path in files:
            local_uri = file_path.as_uri()

            sql = f"""
                PUT '{local_uri}'
                {stage_name}
                AUTO_COMPRESS = FALSE
                OVERWRITE = TRUE
            """

            print(f"Uploading: {file_path.name}")

            cursor.execute(sql)
            results = cursor.fetchall()

            for result in results:
                print(result)

            uploaded_files.append(file_path.name)

        print("File upload completed!")

        return {
            "batch_id": batch_id,
            "files": uploaded_files
        }

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    result = upload_files()
    print(result)
