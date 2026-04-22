# Backblaze B2 API Scripting Toolkit

A collection of Python scripts for interacting with Backblaze B2 Cloud Storage via both the **native B2 API** (using `b2sdk`) and the **S3-compatible API** (using `boto3`).

Each script is self-contained, loads credentials from environment variables, and surfaces actionable output with clear error handling.

---

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure credentials

Create a `.env` file in this directory with your credentials. You can copy the template as a starting point:

```bash
cp .env.example .env
```

Or create `.env` directly — either way, it needs these four variables filled in:

| Variable | Where to find it |
|---|---|
| `B2_APPLICATION_KEY_ID` | Backblaze console → App Keys |
| `B2_APPLICATION_KEY` | Backblaze console → App Keys (shown once at creation) |
| `B2_S3_ENDPOINT` | Bucket details page → Endpoint (e.g. `https://s3.us-west-004.backblazeb2.com`) |
| `B2_REGION` | Extracted from endpoint (e.g. `us-west-004`) |

> **Key scope:** A master application key works for all scripts. A restricted key must have the relevant bucket and capability permissions (`listBuckets`, `readFiles`, `writeFiles`, `deleteFiles`, `listFiles`).

---

## Scripts

### Native B2 API (`native_api/`)

Uses `b2sdk` to talk directly to the Backblaze B2 API.

| Script | Operation | Usage |
|---|---|---|
| `list_buckets.py` | List all buckets | `python list_buckets.py` |
| `create_bucket.py` | Create a new bucket | `python create_bucket.py <bucket-name> <allPublic\|allPrivate>` |
| `list_files.py` | List files in a bucket | `python list_files.py <bucket-name>` |
| `upload_file.py` | Upload a local file | `python upload_file.py <bucket-name> <local-path> [remote-name]` |
| `download_file.py` | Download a file | `python download_file.py <bucket-name> <remote-name> [local-path]` |
| `presigned_url.py` | Generate a time-limited download URL | `python presigned_url.py <bucket-name> <remote-name> [duration-seconds]` |
| `delete_file.py` | Delete a file (all versions) | `python delete_file.py <bucket-name> <remote-name>` |

### S3-Compatible API (`s3_compatible/`)

Uses `boto3` pointed at the Backblaze B2 S3-compatible endpoint.

| Script | Operation | Usage |
|---|---|---|
| `list_buckets.py` | List all buckets | `python list_buckets.py` |
| `create_bucket.py` | Create a new bucket | `python create_bucket.py <bucket-name>` |
| `list_files.py` | List objects in a bucket | `python list_files.py <bucket-name> [prefix]` |
| `upload_file.py` | Upload a local file | `python upload_file.py <bucket-name> <local-path> [object-key]` |
| `download_file.py` | Download an object | `python download_file.py <bucket-name> <object-key> [local-path]` |
| `presigned_url.py` | Generate a presigned GET URL | `python presigned_url.py <bucket-name> <object-key> [expiry-seconds]` |
| `delete_file.py` | Delete an object | `python delete_file.py <bucket-name> <object-key>` |

---

## Error handling notes

- **ExpiredTokenException / unauthorized:** The application key may lack the required capability. Check key permissions in the Backblaze console.
- **FileNotPresent / NoSuchKey:** The remote filename is case-sensitive. Verify with `list_files.py` first.
- **Bucket name conflicts:** B2 bucket names are globally unique across all accounts. Use specific names.
- **Free tier limits:** 10 GB storage, 1 GB/day egress. Download scripts will warn if the file is large.
- **Version stacking:** B2 keeps all file versions by default. `delete_file.py` deletes all versions; individual version deletion requires the file ID (visible in `list_files.py` output).
