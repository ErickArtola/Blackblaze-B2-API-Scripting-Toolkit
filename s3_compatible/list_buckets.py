"""
list_buckets.py — List all B2 buckets via the S3-compatible API (boto3).

Usage:
    python list_buckets.py

Output:
    Prints bucket name and creation date for each bucket.

Parameters:
    None — credentials and endpoint are loaded from .env.

Edge cases:
    - The S3-compatible API uses your B2 application key ID as the AWS access key
      and the application key as the secret. Do not use AWS IAM credentials here.
    - B2_S3_ENDPOINT must match the region your buckets were created in
      (e.g., https://s3.us-west-004.backblazeb2.com). Cross-region bucket listing
      via a single S3 endpoint lists all buckets, but cross-region object operations
      require using the bucket's specific endpoint.
    - A restricted key scoped to one bucket will only list that bucket.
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
    s3 = get_client()

    try:
        response = s3.list_buckets()
    except ClientError as e:
        print(f"ERROR: {e.response['Error']['Code']} — {e.response['Error']['Message']}")
        sys.exit(1)

    buckets = response.get("Buckets", [])

    if not buckets:
        print("No buckets found on this account.")
        return

    print(f"{'BUCKET NAME':<45} CREATED")
    print("-" * 70)
    for b in buckets:
        created = b["CreationDate"].strftime("%Y-%m-%d %H:%M:%S UTC")
        print(f"{b['Name']:<45} {created}")

    print(f"\nTotal: {len(buckets)} bucket(s)")


if __name__ == "__main__":
    main()
