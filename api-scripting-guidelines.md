# General Guidelines for Writing Scripts Against APIs

Vendor-neutral principles for writing reliable, readable, and safe API scripts.

---

## 1. Never hardcode credentials

Credentials belong in environment variables, not in the script itself.

```python
# Bad
api_key = "sk-abc123"

# Good
import os
api_key = os.getenv("API_KEY")
```

Use a `.env` file locally with a library like `python-dotenv`. Provide a `.env.example` with placeholder values so others know what variables are needed without exposing real secrets. Never commit `.env` to version control — add it to `.gitignore`.

---

## 2. Validate inputs before making any API call

Check that required arguments exist and make sense before the script touches the network. This avoids wasting an API call (and potentially a billable request) on bad input.

```python
if len(sys.argv) < 2:
    print("Usage: python script.py <bucket-name>")
    sys.exit(1)

if not os.path.isfile(local_path):
    print(f"ERROR: File not found: {local_path}")
    sys.exit(1)
```

---

## 3. Handle errors explicitly, not generically

Catch specific error codes and translate them into actionable messages. Raw exception output is rarely useful to the person running the script.

```python
# Bad
except Exception as e:
    print(e)

# Good
except ClientError as e:
    code = e.response["Error"]["Code"]
    if code == "NoSuchKey":
        print(f"ERROR: File not found. Use list_files.py to verify the exact name.")
    elif code == "AccessDenied":
        print(f"ERROR: Permission denied. Check that your key has the required capabilities.")
    else:
        print(f"ERROR: {code} — {e.response['Error']['Message']}")
```

Always exit with a non-zero code on failure (`sys.exit(1)`) so the script can be used reliably in pipelines.

---

## 4. Surface actionable output from API responses

Don't just confirm that an operation succeeded — print the information returned by the API that the user will actually need next.

```python
# Weak
print("Upload successful.")

# Better
print("Upload successful.")
print(f"  File ID:  {file_info.id_}")
print(f"  SHA-1:    {file_info.content_sha1}")
print(f"  Size:     {human_size(file_info.size)}")
```

File IDs, checksums, and timestamps are often needed for follow-up operations like deletion or verification. Printing them saves another round-trip.

---

## 5. Use human-readable output for sizes and timestamps

Raw bytes and Unix timestamps are hard to read at a glance. Format them.

```python
def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"

from datetime import datetime, timezone
ts = datetime.fromtimestamp(epoch_ms / 1000, tz=timezone.utc)
print(ts.strftime("%Y-%m-%d %H:%M:%S UTC"))
```

---

## 6. Use optional arguments with sensible defaults

Scripts should work with minimal input but allow overrides for common variations.

```python
# remote_name defaults to the local filename if not provided
remote_name = sys.argv[3] if len(sys.argv) >= 4 else os.path.basename(local_path)

# expiry defaults to 1 hour
expiry = int(sys.argv[3]) if len(sys.argv) >= 4 else 3600
```

---

## 7. Document each script with usage, parameters, and edge cases

A script without documentation requires reading the source to use it. At minimum, every script should have a header comment covering:

- **Usage:** the exact command to run
- **Parameters:** what each argument does, including optional ones
- **Edge cases:** behaviors that aren't obvious — what happens on empty results, what happens to existing files on upload, what limits apply

```python
"""
upload_file.py — Upload a local file to a bucket.

Usage:
    python upload_file.py <bucket-name> <local-path> [remote-name]

Parameters:
    remote-name  Optional. Defaults to the local filename.

Edge cases:
    - Uploading to an existing key creates a new version, not an overwrite.
    - Files over 100 MB are automatically split into parts.
"""
```

---

## 8. Verify before destructive operations

Before deleting, check that the target actually exists and show the user what will be removed. This prevents silent no-ops and accidental deletions of the wrong resource.

```python
# Confirm the object exists before deletion
try:
    head = s3.head_object(Bucket=bucket_name, Key=object_key)
except ClientError as e:
    if e.response["Error"]["Code"] == "404":
        print(f"ERROR: '{object_key}' not found — nothing deleted.")
        sys.exit(1)

# Proceed with deletion and confirm what was removed
s3.delete_object(Bucket=bucket_name, Key=object_key)
print(f"Deleted: {object_key}")
```

---

## 9. Keep each script focused on one operation

Resist the urge to combine operations into a single script. One script per operation makes each one easier to test, debug, and compose in pipelines.

```bash
# Easy to chain focused scripts
python list_files.py my-bucket | grep ".log" | xargs -I{} python delete_file.py my-bucket {}
```

A script that uploads, lists, and conditionally deletes based on flags becomes hard to reason about and harder to reuse.

---

## 10. Use environment variables for configuration, not flags

Values that change between environments (endpoints, regions, account IDs) belong in `.env`, not as required CLI arguments. CLI arguments should be for the data the operation acts on.

```bash
# Bad — endpoint and region are operational config, not per-call data
python upload.py --endpoint https://s3.example.com --region us-east-1 my-bucket file.pdf

# Good — config is in .env, arguments are the actual inputs
python upload_file.py my-bucket file.pdf
```

---

## 11. Understand the difference between the two common API styles

Most cloud storage and SaaS APIs fall into one of two patterns:

| Style | How it works | Common libraries |
|---|---|---|
| **Vendor SDK** | Vendor-provided library wrapping their native API | `b2sdk`, `google-cloud-storage`, `azure-storage-blob` |
| **S3-compatible** | Standard S3 interface, pointed at a non-AWS endpoint | `boto3` with `endpoint_url` |

The S3-compatible approach lets you reuse the same code across providers that support it (Backblaze B2, Cloudflare R2, MinIO). The vendor SDK gives access to provider-specific features not covered by the S3 spec. When both options exist, choose based on whether you need vendor-specific features or cross-provider portability.
