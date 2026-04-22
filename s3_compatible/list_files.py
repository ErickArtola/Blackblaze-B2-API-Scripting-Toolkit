"""
list_files.py — List objects in a B2 bucket via the S3-compatible API (boto3).

Usage:
    python list_files.py <bucket-name> [prefix]

Parameters:
    bucket-name   Name of the bucket to list.
    prefix        (Optional) Filter results to keys starting with this prefix.
                  Useful for listing a specific "folder" (e.g., "uploads/2026/").

Output:
    Prints object key, size (human-readable), and last-modified timestamp.

Edge cases:
    - The S3-compatible API returns only the latest version of each object by default
      (unlike the native API, which surfaces all versions). This mirrors standard
      S3 behavior for non-versioned buckets.
    - B2 automatically paginates results for buckets with more than 1,000 objects.
      This script follows all pages automatically.
    - Object keys are case-sensitive. "Report.pdf" and "report.pdf" are different.
    - An empty bucket or no prefix match prints a message and exits cleanly.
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
    if len(sys.argv) < 2:
        print("Usage: python list_files.py <bucket-name> [prefix]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    prefix = sys.argv[2] if len(sys.argv) >= 3 else ""

    s3 = get_client()
    paginator = s3.get_paginator("list_objects_v2")

    kwargs = {"Bucket": bucket_name}
    if prefix:
        kwargs["Prefix"] = prefix

    objects = []
    try:
        for page in paginator.paginate(**kwargs):
            objects.extend(page.get("Contents", []))
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "NoSuchBucket":
            print(f"ERROR: Bucket '{bucket_name}' not found.")
        else:
            print(f"ERROR: {code} — {e.response['Error']['Message']}")
        sys.exit(1)

    if not objects:
        msg = f"No objects found in bucket '{bucket_name}'"
        print(msg + (f" with prefix '{prefix}'." if prefix else "."))
        return

    print(f"{'OBJECT KEY':<55} {'SIZE':>10}  LAST MODIFIED")
    print("-" * 95)
    for obj in objects:
        modified = obj["LastModified"].strftime("%Y-%m-%d %H:%M:%S UTC")
        print(f"{obj['Key']:<55} {human_size(obj['Size']):>10}  {modified}")

    print(f"\nTotal: {len(objects)} object(s)")


if __name__ == "__main__":
    main()
