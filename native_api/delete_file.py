"""
delete_file.py — Delete all versions of a file from a B2 bucket (native B2 API).

Usage:
    python delete_file.py <bucket-name> <remote-name>

Parameters:
    bucket-name   Name of the bucket containing the file.
    remote-name   Name of the file in B2 to delete (case-sensitive). All versions
                  of this filename will be removed.

Output:
    Lists each deleted version (file ID and upload timestamp) and a final count.

Edge cases:
    - B2 retains all file versions by default. This script deletes ALL versions of
      the given filename, not just the latest. To delete a single version, use the
      file ID directly (visible via list_files.py with --all-versions).
    - A "hide" marker counts as a version and is deleted along with file data versions.
    - The key must have deleteFiles capability for the target bucket.
    - Deletion is immediate and irreversible — there is no trash or recovery option.
    - If the filename does not exist, the script reports this clearly and exits.
"""

import os
import sys
from datetime import datetime, timezone
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")


def main():
    if len(sys.argv) < 3:
        print("Usage: python delete_file.py <bucket-name> <remote-name>")
        sys.exit(1)

    bucket_name = sys.argv[1]
    remote_name = sys.argv[2]

    if not KEY_ID or not APP_KEY:
        print("ERROR: B2_APPLICATION_KEY_ID and B2_APPLICATION_KEY must be set in .env")
        sys.exit(1)

    info = InMemoryAccountInfo()
    api = B2Api(info)

    try:
        api.authorize_account("production", KEY_ID, APP_KEY)
    except Exception as e:
        print(f"ERROR: Authorization failed — {e}")
        sys.exit(1)

    try:
        bucket = api.get_bucket_by_name(bucket_name)
    except Exception as e:
        print(f"ERROR: Could not access bucket '{bucket_name}' — {e}")
        sys.exit(1)

    # Collect all versions of this specific file name
    versions = []
    for file_version, _ in bucket.ls(
        folder_to_list="",
        latest_only=False,
        recursive=True,
    ):
        if file_version.file_name == remote_name:
            versions.append(file_version)

    if not versions:
        print(f"No file named '{remote_name}' found in bucket '{bucket_name}'.")
        print("Use list_files.py to verify the exact filename (case-sensitive).")
        sys.exit(1)

    print(f"Found {len(versions)} version(s) of '{remote_name}'. Deleting all ...")

    deleted = 0
    for v in versions:
        try:
            ts = datetime.fromtimestamp(v.upload_timestamp / 1000, tz=timezone.utc)
            api.delete_file_version(v.id_, v.file_name)
            print(f"  Deleted version {v.id_} (uploaded {ts.strftime('%Y-%m-%d %H:%M:%S UTC')})")
            deleted += 1
        except Exception as e:
            print(f"  WARNING: Could not delete version {v.id_} — {e}")

    print(f"\n{deleted}/{len(versions)} version(s) deleted.")


if __name__ == "__main__":
    main()
