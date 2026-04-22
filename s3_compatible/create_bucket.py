"""
create_bucket.py — Create a new B2 bucket via the S3-compatible API (boto3).

Usage:
    python create_bucket.py <bucket-name>

Parameters:
    bucket-name   Name for the new bucket. Globally unique across all B2 accounts.
                  3–50 characters, letters/digits/hyphens only. No underscores.

Output:
    Confirms creation with the bucket name and endpoint location.

Edge cases:
    - Bucket names are globally unique. Use specific, non-generic names.
    - The S3-compatible API creates buckets as allPrivate by default. To change
      access type, use the Backblaze console or the native B2 API (create_bucket.py
      in the native_api/ folder supports allPublic/allPrivate selection).
    - The bucket is created in the region implied by B2_S3_ENDPOINT. To create in
      a different region, update B2_S3_ENDPOINT in .env before running.
    - B2 does not support S3-style LocationConstraint — omit it in the request.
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
    if len(sys.argv) < 2:
        print("Usage: python create_bucket.py <bucket-name>")
        sys.exit(1)

    bucket_name = sys.argv[1]
    s3 = get_client()

    try:
        # B2 does not honor CreateBucketConfiguration — omit it
        s3.create_bucket(Bucket=bucket_name)
        print(f"Bucket created successfully.")
        print(f"  Name:     {bucket_name}")
        print(f"  Endpoint: {ENDPOINT}/{bucket_name}")
    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code == "BucketAlreadyExists":
            print(f"ERROR: A bucket named '{bucket_name}' already exists (globally unique across all B2 accounts).")
        elif code == "InvalidBucketName":
            print(f"ERROR: '{bucket_name}' is not a valid bucket name. Use 3–50 alphanumeric characters or hyphens.")
        else:
            print(f"ERROR: {code} — {e.response['Error']['Message']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
