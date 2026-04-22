"""
presigned_url.py — Generate a presigned GET URL for a B2 object (S3-compatible API).

Usage:
    python presigned_url.py <bucket-name> <object-key> [expiry-seconds]

Parameters:
    bucket-name     Name of the bucket containing the object.
    object-key      Key of the object in B2 (case-sensitive).
    expiry-seconds  (Optional) URL validity duration in seconds. Default: 3600 (1 hour).
                    Maximum supported by B2: 604800 (7 days).

Output:
    Prints the presigned URL, which can be shared for time-limited anonymous download.

Edge cases:
    - Presigned URLs embed your application key credentials. Anyone with the URL can
      download the file until it expires — treat them as sensitive.
    - B2 honors presigned URLs for both allPublic and allPrivate buckets. For public
      buckets, the permanent URL is simpler; presigned URLs are most useful for
      private buckets with controlled access windows.
    - The URL is generated locally by boto3 without making an API call. The object
      does not need to exist at generation time, but it must exist when the URL is used.
    - Presigned URLs cannot be revoked. Set short expiry windows for sensitive content.
    - The key used to sign must remain active for the URL to work. Deleting or rotating
      the key before expiry invalidates all URLs signed with it.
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

DEFAULT_EXPIRY = 3600
MAX_EXPIRY = 604800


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
        print("Usage: python presigned_url.py <bucket-name> <object-key> [expiry-seconds]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    object_key = sys.argv[2]

    try:
        expiry = int(sys.argv[3]) if len(sys.argv) >= 4 else DEFAULT_EXPIRY
        if expiry < 1 or expiry > MAX_EXPIRY:
            raise ValueError
    except ValueError:
        print(f"ERROR: expiry-seconds must be an integer between 1 and {MAX_EXPIRY} (7 days).")
        sys.exit(1)

    s3 = get_client()

    # Verify the object exists before generating the URL
    try:
        s3.head_object(Bucket=bucket_name, Key=object_key)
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
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": bucket_name, "Key": object_key},
            ExpiresIn=expiry,
        )
    except Exception as e:
        print(f"ERROR: Could not generate presigned URL — {e}")
        sys.exit(1)

    hours = expiry // 3600
    minutes = (expiry % 3600) // 60
    seconds = expiry % 60
    if hours:
        duration_str = f"{hours}h {minutes}m"
    elif minutes:
        duration_str = f"{minutes}m {seconds}s"
    else:
        duration_str = f"{seconds}s"

    print(f"Presigned URL for '{bucket_name}/{object_key}':")
    print(f"  {url}")
    print(f"\n  Valid for: {duration_str}")
    print(f"  Note: The URL is valid as long as the signing key ({KEY_ID[:8]}...) remains active.")


if __name__ == "__main__":
    main()
