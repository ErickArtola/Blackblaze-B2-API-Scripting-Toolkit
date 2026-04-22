"""
list_buckets.py — List all B2 buckets on the account (native B2 API).

Usage:
    python list_buckets.py

Output:
    Prints bucket name, type (allPublic/allPrivate), and bucket ID for each bucket.

Parameters:
    None — credentials are loaded from .env.

Edge cases:
    - An account with no buckets prints a message and exits cleanly.
    - A restricted key scoped to a single bucket will only show that bucket.
    - Master keys list all buckets; restricted keys with listBuckets capability
      list only their allowed bucket.
"""

import os
import sys
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")

if not KEY_ID or not APP_KEY:
    print("ERROR: B2_APPLICATION_KEY_ID and B2_APPLICATION_KEY must be set in .env")
    sys.exit(1)


def main():
    info = InMemoryAccountInfo()
    api = B2Api(info)

    try:
        api.authorize_account("production", KEY_ID, APP_KEY)
    except Exception as e:
        print(f"ERROR: Authorization failed — {e}")
        sys.exit(1)

    # Restricted keys are scoped to one bucket; pass that name to avoid RestrictedBucket error
    allowed_bucket = info.get_allowed().get("bucketName")
    buckets = api.list_buckets(bucket_name=allowed_bucket) if allowed_bucket else api.list_buckets()

    if not buckets:
        print("No buckets found on this account.")
        return

    print(f"{'BUCKET NAME':<40} {'TYPE':<14} BUCKET ID")
    print("-" * 80)
    for bucket in buckets:
        print(f"{bucket.name:<40} {bucket.type_:<14} {bucket.id_}")

    print(f"\nTotal: {len(buckets)} bucket(s)")


if __name__ == "__main__":
    main()
