"""
list_files.py — List all files in a B2 bucket (native B2 API).

Usage:
    python list_files.py <bucket-name>

Parameters:
    bucket-name   Name of the bucket to list. The key must have listFiles capability
                  for this bucket.

Output:
    Prints file name, size (human-readable), upload timestamp, and file ID for each
    file. File ID is useful for targeted version deletion.

Edge cases:
    - B2 retains all file versions by default. This script lists only the most recent
      version of each file (hide markers are filtered out).
    - Buckets with thousands of files are paginated automatically by b2sdk.
    - A bucket with no files prints a message and exits cleanly.
    - File names are case-sensitive on B2. "Report.pdf" and "report.pdf" are different files.
"""

import os
import sys
from datetime import datetime, timezone
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")


def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def main():
    if len(sys.argv) < 2:
        print("Usage: python list_files.py <bucket-name>")
        sys.exit(1)

    bucket_name = sys.argv[1]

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

    files = []
    for file_version, _ in bucket.ls(latest_only=True, recursive=True):
        if file_version.action == "hide":
            continue
        files.append(file_version)

    if not files:
        print(f"No files found in bucket '{bucket_name}'.")
        return

    print(f"{'FILE NAME':<50} {'SIZE':>10}  {'UPLOADED':>24}  FILE ID")
    print("-" * 110)
    for f in files:
        ts = datetime.fromtimestamp(f.upload_timestamp / 1000, tz=timezone.utc)
        uploaded = ts.strftime("%Y-%m-%d %H:%M:%S UTC")
        print(f"{f.file_name:<50} {human_size(f.size):>10}  {uploaded:>24}  {f.id_}")

    print(f"\nTotal: {len(files)} file(s)")


if __name__ == "__main__":
    main()
