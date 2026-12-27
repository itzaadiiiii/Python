# This script zips the logs and upload it to S3 bucket.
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
