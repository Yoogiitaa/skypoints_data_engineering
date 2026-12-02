
from pathlib import Path
from skypoints_connections import get_connection


def upload_files():

    # Locate the project root
    project_root = Path(__file__).resolve().parent.parent

    files = [
        project_root / "sample_data" / "members.txt",
        project_root / "sample_data" / "redemptions.json"
    ]

    stage_name = "@SKYPOINTS_DB.STAGING.SKYPOINTS_INBOUND_STAGE"

    conn = get_connection()
    cursor = conn.cursor()

    try:
        for file_path in files:

            if not file_path.exists():
                raise FileNotFoundError(
                    f"File not found: {file_path}"
                )

            local_uri = f"file://{file_path.as_posix()}"

            sql = f"""
                PUT '{local_uri}'
                {stage_name}
                AUTO_COMPRESS = FALSE
                OVERWRITE = TRUE
            """

            print(f"Uploading: {file_path.name}")

            cursor.execute(sql)

            for result in cursor.fetchall():
                print(result)

        print("File upload completed!")

    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    upload_files()
