"""
upload_file.py — Upload a local file to a B2 bucket (native B2 API).

Usage:
    python upload_file.py <bucket-name> <local-path> [remote-name]

Parameters:
    bucket-name   Name of the destination bucket.
    local-path    Path to the local file to upload.
    remote-name   (Optional) Name to store the file as in B2. Defaults to the
                  local filename (basename only, no directory path).

Output:
    Prints the file ID, remote name, size, and content hash (SHA-1) on success.

Edge cases:
    - If the remote-name already exists in the bucket, B2 creates a new version
      rather than overwriting. The previous version is retained until explicitly deleted.
    - b2sdk computes and verifies the SHA-1 checksum automatically; upload integrity
      is confirmed before this script reports success.
    - Large files (>100 MB) are uploaded as multiple parts automatically by b2sdk.
    - The key must have writeFiles capability for the target bucket.
"""

import os
import sys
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
    if len(sys.argv) < 3:
        print("Usage: python upload_file.py <bucket-name> <local-path> [remote-name]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    local_path = sys.argv[2]
    remote_name = sys.argv[3] if len(sys.argv) >= 4 else os.path.basename(local_path)

    if not os.path.isfile(local_path):
        print(f"ERROR: Local file not found: {local_path}")
        sys.exit(1)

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

    file_size = os.path.getsize(local_path)
    print(f"Uploading '{local_path}' ({human_size(file_size)}) → {bucket_name}/{remote_name} ...")

    try:
        file_info = bucket.upload_local_file(
            local_file=local_path,
            file_name=remote_name,
        )
        print("Upload successful.")
        print(f"  Remote name: {file_info.file_name}")
        print(f"  File ID:     {file_info.id_}")
        print(f"  Size:        {human_size(file_info.size)}")
        print(f"  SHA-1:       {file_info.content_sha1}")
    except Exception as e:
        print(f"ERROR: Upload failed — {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
