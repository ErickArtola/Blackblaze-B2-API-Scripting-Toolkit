"""
download_file.py — Download an object from a B2 bucket via the S3-compatible API (boto3).

Usage:
    python download_file.py <bucket-name> <object-key> [local-path]

Parameters:
    bucket-name   Name of the source bucket.
    object-key    Key of the object in B2 (case-sensitive). Use list_files.py to verify.
    local-path    (Optional) Local path to save the file. Defaults to the current
                  directory using the object key basename as the filename.

Output:
    Prints the saved path, file size, and ETag checksum on success.

Edge cases:
    - Object keys containing slashes (e.g., "backups/2026/data.tar.gz") will be
      saved to the local filename extracted from the last path component, unless
      local-path is specified explicitly.
    - If local-path points to an existing file, it will be overwritten without prompt.
    - The key must have readFiles capability for the target bucket.
    - Free tier allows 1 GB/day of egress. Large downloads count against this limit.
    - boto3 streams the download, so memory usage stays low regardless of file size.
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
        print("Usage: python download_file.py <bucket-name> <object-key> [local-path]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    object_key = sys.argv[2]
    local_path = sys.argv[3] if len(sys.argv) >= 4 else os.path.basename(object_key)

    s3 = get_client()
    print(f"Downloading '{bucket_name}/{object_key}' → '{local_path}' ...")

    try:
        head = s3.head_object(Bucket=bucket_name, Key=object_key)
        size = head["ContentLength"]
        etag = head["ETag"].strip('"')

        s3.download_file(bucket_name, object_key, local_path)

        print("Download successful.")
        print(f"  Saved to: {os.path.abspath(local_path)}")
        print(f"  Size:     {human_size(size)}")
        print(f"  ETag:     {etag}")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("NoSuchKey", "404"):
            print(f"ERROR: Object '{object_key}' not found in bucket '{bucket_name}'.")
            print("       Use list_files.py to verify the exact key (case-sensitive).")
        elif code == "NoSuchBucket":
            print(f"ERROR: Bucket '{bucket_name}' not found.")
        else:
            print(f"ERROR: {code} — {e.response['Error']['Message']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
