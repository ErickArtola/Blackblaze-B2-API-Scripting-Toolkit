"""
download_file.py — Download a file from a B2 bucket (native B2 API).

Usage:
    python download_file.py <bucket-name> <remote-name> [local-path]

Parameters:
    bucket-name   Name of the source bucket.
    remote-name   Name of the file in B2 (case-sensitive).
    local-path    (Optional) Local path to save the file. Defaults to the current
                  directory using the remote filename as the local filename.

Output:
    Prints download progress and confirms the local path and SHA-1 checksum on success.

Edge cases:
    - File names are case-sensitive. Use list_files.py to verify the exact name.
    - If local-path points to an existing file, it will be overwritten without prompt.
    - b2sdk verifies the SHA-1 checksum after download; a mismatch raises an exception.
    - Downloading from a private bucket requires the key to have readFiles capability.
    - Free tier allows 1 GB/day of egress. Large downloads count against this limit.
"""

import os
import sys
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")


def main():
    if len(sys.argv) < 3:
        print("Usage: python download_file.py <bucket-name> <remote-name> [local-path]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    remote_name = sys.argv[2]
    local_path = sys.argv[3] if len(sys.argv) >= 4 else os.path.basename(remote_name)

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

    print(f"Downloading '{bucket_name}/{remote_name}' → '{local_path}' ...")

    try:
        downloaded = bucket.download_file_by_name(remote_name)
        downloaded.save_to(local_path)

        file_info = downloaded.response.headers
        content_length = file_info.get("Content-Length", "unknown")
        sha1 = file_info.get("X-Bz-Content-Sha1", "unknown")

        print("Download successful.")
        print(f"  Saved to: {os.path.abspath(local_path)}")
        print(f"  Size:     {content_length} bytes")
        print(f"  SHA-1:    {sha1}")
    except Exception as e:
        error_msg = str(e)
        if "fileNotPresent" in error_msg or "not_found" in error_msg.lower():
            print(f"ERROR: File '{remote_name}' not found in bucket '{bucket_name}'.")
            print("       Use list_files.py to verify the exact filename (case-sensitive).")
        else:
            print(f"ERROR: Download failed — {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
