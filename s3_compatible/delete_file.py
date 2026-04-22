"""
delete_file.py — Delete an object from a B2 bucket via the S3-compatible API (boto3).

Usage:
    python delete_file.py <bucket-name> <object-key>

Parameters:
    bucket-name   Name of the bucket containing the object.
    object-key    Key of the object to delete (case-sensitive).

Output:
    Confirms deletion with the bucket name and object key.

Edge cases:
    - The S3-compatible DELETE operation removes only the latest version of the object
      (the current visible version). Previous B2 file versions are retained and must
      be deleted separately via the native B2 API (delete_file.py in native_api/).
    - Deleting a non-existent key does not raise an error in S3-compatible mode —
      the API returns 204 No Content regardless. This script verifies existence first
      and reports clearly if the object is not found.
    - Deletion is immediate and irreversible. There is no trash or recovery option.
    - The key must have deleteFiles capability for the target bucket.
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


def main():
    if len(sys.argv) < 3:
        print("Usage: python delete_file.py <bucket-name> <object-key>")
        sys.exit(1)

    bucket_name = sys.argv[1]
    object_key = sys.argv[2]

    s3 = get_client()

    # Verify the object exists before attempting deletion
    try:
        head = s3.head_object(Bucket=bucket_name, Key=object_key)
        etag = head["ETag"].strip('"')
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

    try:
        s3.delete_object(Bucket=bucket_name, Key=object_key)
        print(f"Deleted successfully.")
        print(f"  Bucket: {bucket_name}")
        print(f"  Key:    {object_key}")
        print(f"  ETag:   {etag}")
        print(f"\n  Note: Only the latest version was removed. Previous B2 versions, if any,")
        print(f"        must be deleted via the native API (native_api/delete_file.py).")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        print(f"ERROR: {code} — {e.response['Error']['Message']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
