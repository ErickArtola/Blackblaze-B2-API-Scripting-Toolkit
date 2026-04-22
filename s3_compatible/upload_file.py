"""
upload_file.py — Upload a local file to a B2 bucket via the S3-compatible API (boto3).

Usage:
    python upload_file.py <bucket-name> <local-path> [object-key]

Parameters:
    bucket-name   Name of the destination bucket.
    local-path    Path to the local file to upload.
    object-key    (Optional) Key (path) to store the object as in B2. Defaults to
                  the local filename (basename only). Use slashes to simulate folders
                  (e.g., "backups/2026/data.tar.gz").

Output:
    Prints the ETag (MD5 checksum) and object key on success.

Edge cases:
    - Uploading to an existing key creates a new version in B2 (versioning behavior).
      The previous content is retained until explicitly deleted.
    - boto3 uses multipart upload automatically for files over 8 MB.
    - The ETag returned by B2 for multipart uploads is not a simple MD5 — it reflects
      the multipart assembly checksum, matching standard S3 behavior.
    - The key must have writeFiles capability for the target bucket.
    - Folder simulation: B2 has no real folders; slashes in key names create the
      appearance of a directory hierarchy in the console and list output.
"""

import os
import sys
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")
ENDPOINT = os.getenv("B2_S3_ENDPOINT")
REGION = os.getenv("B2_REGION", "us-west-004")


def get_client():
    if not KEY_ID or not APP_KEY or not ENDPOINT:
        print("ERROR: B2_APPLICATION_KEY_ID, B2_APPLICATION_KEY, and B2_S3_ENDPOINT must be set in .env")
        sys.exit(1)
    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        aws_access_key_id=KEY_ID,
        aws_secret_access_key=APP_KEY,
        region_name=REGION,
    )


def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def main():
    if len(sys.argv) < 3:
        print("Usage: python upload_file.py <bucket-name> <local-path> [object-key]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    local_path = sys.argv[2]
    object_key = sys.argv[3] if len(sys.argv) >= 4 else os.path.basename(local_path)

    if not os.path.isfile(local_path):
        print(f"ERROR: Local file not found: {local_path}")
        sys.exit(1)

    s3 = get_client()
    file_size = os.path.getsize(local_path)
    print(f"Uploading '{local_path}' ({human_size(file_size)}) → {bucket_name}/{object_key} ...")

    try:
        response = s3.upload_file(local_path, bucket_name, object_key)
        # Confirm by fetching object metadata
        head = s3.head_object(Bucket=bucket_name, Key=object_key)
        print("Upload successful.")
        print(f"  Object key: {object_key}")
        print(f"  Size:       {human_size(head['ContentLength'])}")
        print(f"  ETag:       {head['ETag'].strip('\"')}")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "NoSuchBucket":
            print(f"ERROR: Bucket '{bucket_name}' not found.")
        else:
            print(f"ERROR: {code} — {e.response['Error']['Message']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
