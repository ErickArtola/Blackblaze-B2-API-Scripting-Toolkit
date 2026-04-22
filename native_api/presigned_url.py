"""
presigned_url.py — Generate a time-limited download URL for a B2 file (native B2 API).

Usage:
    python presigned_url.py <bucket-name> <remote-name> [duration-seconds]

Parameters:
    bucket-name       Name of the bucket containing the file.
    remote-name       Name of the file in B2 (case-sensitive).
    duration-seconds  (Optional) How long the URL stays valid, in seconds.
                      Default: 3600 (1 hour). Maximum: 604800 (7 days).

Output:
    Prints the download URL with the embedded authorization token.

Edge cases:
    - For allPublic buckets, this script still works but the URL is unnecessary —
      files are already publicly accessible via their permanent download URL.
    - For allPrivate buckets, this generates a download authorization token scoped
      to the specific file and duration.
    - The token is embedded in the URL as an authorizationToken query parameter.
    - Tokens cannot be revoked once issued; set short durations for sensitive files.
    - The key used to generate the token must have shareFiles capability.
"""

import os
import sys
from dotenv import load_dotenv
from b2sdk.v2 import B2Api, InMemoryAccountInfo

load_dotenv()

KEY_ID = os.getenv("B2_APPLICATION_KEY_ID")
APP_KEY = os.getenv("B2_APPLICATION_KEY")

DEFAULT_DURATION = 3600


def main():
    if len(sys.argv) < 3:
        print("Usage: python presigned_url.py <bucket-name> <remote-name> [duration-seconds]")
        sys.exit(1)

    bucket_name = sys.argv[1]
    remote_name = sys.argv[2]

    try:
        duration = int(sys.argv[3]) if len(sys.argv) >= 4 else DEFAULT_DURATION
        if duration < 1 or duration > 604800:
            raise ValueError
    except ValueError:
        print("ERROR: duration-seconds must be an integer between 1 and 604800 (7 days).")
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
        bucket = api.get_bucket_by_name(bucket_name)
    except Exception as e:
        print(f"ERROR: Could not access bucket '{bucket_name}' — {e}")
        sys.exit(1)

    try:
        download_auth = api.get_download_url_for_file_name(bucket_name, remote_name)

        # For private buckets, obtain a scoped download authorization token
        if bucket.type_ == "allPrivate":
            auth_token = bucket.get_download_url(remote_name)
            # Request a file-level download authorization
            token_response = api.session.get_download_authorization(
                bucket_id=bucket.id_,
                file_name_prefix=remote_name,
                valid_duration_in_seconds=duration,
            )
            base_url = api.get_download_url_for_file_name(bucket_name, remote_name)
            url = f"{base_url}?Authorization={token_response['authorizationToken']}"
        else:
            url = download_auth

        hours = duration // 3600
        minutes = (duration % 3600) // 60
        duration_str = f"{hours}h {minutes}m" if hours else f"{minutes}m {duration % 60}s"

        print(f"Download URL for '{bucket_name}/{remote_name}':")
        print(f"  {url}")
        print(f"\n  Valid for: {duration_str}")
        print(f"  Bucket type: {bucket.type_}")
        if bucket.type_ == "allPublic":
            print("  Note: Bucket is public — this URL does not require an auth token.")

    except Exception as e:
        print(f"ERROR: Could not generate URL — {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
