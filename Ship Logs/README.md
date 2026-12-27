For an AWS environment, you can use **Python + Boto3** to compress application logs into a ZIP file and upload it to an S3 bucket. Pass the bucket name as a command-line argument.

### **1. Python script —&#x20;**`upload_logs_to_s3.py`

```python

import os
import sys
import zipfile
import boto3
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def zip_logs(log_dir, zip_file):

    if not os.path.isdir(log_dir):
        raise FileNotFoundError(f"Log directory not found: {log_dir}")

    logging.info(f"Compressing logs from {log_dir}")

    with zipfile.ZipFile(
        zip_file, "w", compression=zipfile.ZIP_DEFLATED
    ) as archive:

        for root, dirs, files in os.walk(log_dir):
            for file in files:
                file_path = os.path.join(root, file)
                archive.write(
                    file_path,
                    os.path.relpath(file_path, log_dir)
                )

    logging.info(f"Logs compressed successfully: {zip_file}")


def upload_to_s3(zip_file, bucket_name):

    s3 = boto3.client("s3")

    # Organize logs by date in S3
    s3_key = (
        f"application-logs/{datetime.now():%Y/%m/%d}/"
        f"{os.path.basename(zip_file)}"
    )

    logging.info(f"Uploading archive to s3://{bucket_name}/{s3_key}")

    s3.upload_file(
        zip_file,
        bucket_name,
        s3_key
    )

    logging.info("Upload completed successfully!")


def main():

    if len(sys.argv) != 3:
        print(
            "Usage: python upload_logs_to_s3.py "
            "<log_directory> <bucket_name>"
        )
        sys.exit(1)

    log_dir = sys.argv[1]
    bucket_name = sys.argv[2]

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_file = f"logs_{timestamp}.zip"

    try:
        zip_logs(log_dir, zip_file)
        upload_to_s3(zip_file, bucket_name)

    except Exception:
        logging.exception("Log backup failed")
        sys.exit(1)

    finally:
        # Remove local ZIP after successful upload
        if os.path.exists(zip_file):
            os.remove(zip_file)
            logging.info("Temporary ZIP file cleaned up")


if __name__ == "__main__":
    main()

```

### **2. Install dependencies**

```bash
pip install boto3
```

### **3. Execute the script**

```bash
python upload_logs_to_s3.py /var/log/myapp my-company-logs
```

Here:

- `/var/log/myapp` → Directory containing application logs.
- `my-company-logs` → S3 bucket name.

### **4. AWS authentication**

The script uses the standard AWS credential chain.

For example:

```bash
aws configure
```

Or, preferably in production:

- EC2 → IAM Instance Role.
- EKS → EKS Pod Identity / IRSA.
- ECS → ECS Task Role.
- On-premises → IAM Roles Anywhere or another approved identity federation mechanism.

Minimum IAM permissions:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::my-company-logs/application-logs/*"
    }
  ]
}
```

### **5. Expected S3 structure**

```plaintext
s3://my-company-logs/
└── application-logs/
    └── 2026/
        └── 12/
            └── 27/
                └── logs_20261227_235700.zip
```

### **6. Production interview considerations**

If an interviewer asks how you would make this production-ready:

| Requirement    | Implementation                            |
| -------------- | ----------------------------------------- |
| Authentication | IAM Role, no hardcoded keys               |
| Encryption     | S3 SSE-KMS                                |
| Lifecycle      | Move old logs to Glacier                  |
| Retention      | 30–90 days, based on compliance           |
| Reliability    | Retry with exponential backoff            |
| Large files    | Boto3 multipart upload                    |
| Monitoring     | CloudWatch logs and metrics               |
| Scheduling     | Linux cron or Kubernetes CronJob          |
| Security       | Least-privilege IAM and private S3 bucket |

**Interview explanation:**

"I developed a Python automation script using Boto3 that accepts a log directory and S3 bucket as input, compresses application logs into a ZIP archive, and uploads it to S3. In production, I would run it through a scheduled CronJob or cron, use IAM roles for authentication, enable encryption and lifecycle policies, and implement retries and monitoring to ensure reliable log backups."

**One important production improvement:** The sample script assumes logs aren't actively being modified during compression. For production workloads, use log rotation or snapshot-based collection to avoid inconsistent archives. Also, retain the local archive until the upload is verified rather than deleting it after an unverified transfer.
