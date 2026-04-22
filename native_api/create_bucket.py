"""
create_bucket.py — Create a new B2 bucket (native B2 API).

Usage:
    python create_bucket.py <bucket-name> <allPublic|allPrivate>

Parameters:
    bucket-name   Name for the new bucket. Must be globally unique across all B2 accounts,
                  3–50 characters, letters/digits/hyphens only, no underscores.
    bucket-type   Access level: allPublic (files downloadable without auth) or
                  allPrivate (requires authorization token to download).

Edge cases:
    - Bucket names are globally unique across ALL Backblaze accounts, not just yours.
      Use specific, non-generic names to avoid conflicts.
    - The free tier supports up to 1 bucket (varies — check your account limits).
    - If a bucket with this name already exists on your account, B2 returns a
      duplicate_bucket_name error.
    - Bucket names cannot contain underscores or start/end with hyphens.
"""

import os
import sys
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")

VALID_TYPES = {"allPublic", "allPrivate"}


def main():
    if len(sys.argv) < 3:
        print("Usage: python create_bucket.py <bucket-name> <allPublic|allPrivate>")
        sys.exit(1)

    bucket_name = sys.argv[1]
    bucket_type = sys.argv[2]

    if bucket_type not in VALID_TYPES:
        print(f"ERROR: bucket-type must be one of: {', '.join(VALID_TYPES)}")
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
        bucket = api.create_bucket(bucket_name, bucket_type)
        print(f"Bucket created successfully.")
        print(f"  Name:      {bucket.name}")
        print(f"  Type:      {bucket.type_}")
        print(f"  Bucket ID: {bucket.id_}")
    except Exception as e:
        error_msg = str(e)
        if "duplicate_bucket_name" in error_msg:
            print(f"ERROR: A bucket named '{bucket_name}' already exists (globally unique across all B2 accounts).")
        elif "invalid_bucket_name" in error_msg:
            print(f"ERROR: '{bucket_name}' is not a valid bucket name. Use 3–50 alphanumeric characters or hyphens.")
        else:
            print(f"ERROR: Failed to create bucket — {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
