"""
AWS Handler — S3 Upload & SNS Notification
=============================================
Handles all AWS interactions with graceful degradation.
If AWS credentials are missing or invalid, the app continues
to function normally — events are still stored in SQLite.
"""

import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def _get_boto3_client(service, app):
    """
    Create a boto3 client with credentials from app config.
    
    Lazy-imports boto3 to avoid hard dependency at module level.
    Returns None if boto3 is unavailable or creds are missing.
    
    Args:
        service (str): AWS service name ('s3', 'sns')
        app: Flask application instance
    
    Returns:
        boto3.client | None: Configured client, or None on failure
    """
    try:
        import boto3

        access_key = app.config.get("AWS_ACCESS_KEY_ID", "")
        secret_key = app.config.get("AWS_SECRET_ACCESS_KEY", "")
        region = app.config.get("AWS_REGION", "us-east-1")

        if not access_key or not secret_key:
            logger.warning(
                "AWS credentials not configured — %s operations will be skipped.", service
            )
            return None

        return boto3.client(
            service,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
        )
    except ImportError:
        logger.warning("boto3 not installed — AWS %s operations will be skipped.", service)
        return None
    except Exception as e:
        logger.error("Failed to create boto3 %s client: %s", service, str(e))
        return None


# ════════════════════════════════════════════════════════════════════════
# S3: Upload Event JSON Log
# ════════════════════════════════════════════════════════════════════════
def upload_to_s3(event_data, app):
    """
    Upload event data as a JSON file to the configured S3 bucket.
    
    File path format: events/{YYYY}/{MM}/{DD}/{event_type}_{timestamp}.json
    This creates a date-partitioned structure for easy querying.
    
    Args:
        event_data (dict): The parsed event data to upload
        app: Flask application instance
    
    Returns:
        bool: True if upload succeeded, False otherwise
    """
    bucket_name = app.config.get("S3_BUCKET_NAME", "")
    if not bucket_name:
        logger.info("S3_BUCKET_NAME not configured — skipping S3 upload.")
        return False

    client = _get_boto3_client("s3", app)
    if client is None:
        return False

    try:
        # Generate a date-partitioned S3 key
        now = datetime.now(timezone.utc)
        s3_key = (
            f"events/{now.strftime('%Y/%m/%d')}/"
            f"{event_data.get('event_type', 'unknown')}_{now.strftime('%H%M%S_%f')}.json"
        )

        # Serialize and upload
        json_body = json.dumps(event_data, indent=2, default=str)
        client.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=json_body.encode("utf-8"),
            ContentType="application/json",
        )

        logger.info("✓ Uploaded event to S3: s3://%s/%s", bucket_name, s3_key)
        return True

    except Exception as e:
        logger.error("✗ S3 upload failed: %s", str(e))
        return False


# ════════════════════════════════════════════════════════════════════════
# SNS: Send Email Notification
# ════════════════════════════════════════════════════════════════════════
def send_sns_notification(event_data, app):
    """
    Publish a notification to the configured SNS topic.
    
    Sends a formatted email-style message with event details.
    Subscribers (email, SMS, etc.) receive real-time alerts.
    
    Args:
        event_data (dict): The parsed event data
        app: Flask application instance
    
    Returns:
        bool: True if notification sent, False otherwise
    """
    topic_arn = app.config.get("SNS_TOPIC_ARN", "")
    if not topic_arn:
        logger.info("SNS_TOPIC_ARN not configured — skipping notification.")
        return False

    client = _get_boto3_client("sns", app)
    if client is None:
        return False

    try:
        # Build a human-readable notification message
        event_type = event_data.get("event_type", "unknown").upper()
        repo = event_data.get("repo_name", "unknown")
        branch = event_data.get("branch", "—")
        author = event_data.get("author", "unknown")
        message_text = event_data.get("commit_message", "")
        status = event_data.get("status", "unknown")
        timestamp = event_data.get("timestamp", "")

        subject = f"🔔 [{event_type}] {repo} — {branch}"

        body = (
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  DEVOPS PIPELINE EVENT\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            f"  Event Type : {event_type}\n"
            f"  Repository : {repo}\n"
            f"  Branch     : {branch}\n"
            f"  Author     : {author}\n"
            f"  Status     : {status}\n"
            f"  Time       : {timestamp}\n\n"
            f"  Message:\n"
            f"  {message_text}\n\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"  DevOps Pipeline Visualizer\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        )

        # SNS subject line max is 100 chars
        client.publish(
            TopicArn=topic_arn,
            Subject=subject[:100],
            Message=body,
        )

        logger.info("✓ SNS notification sent for %s event on %s", event_type, repo)
        return True

    except Exception as e:
        logger.error("✗ SNS notification failed: %s", str(e))
        return False
