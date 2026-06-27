# ══════════════════════════════════════════════════════
# Terraform — S3 Bucket for Event Logs
# ══════════════════════════════════════════════════════
# Creates a private S3 bucket with:
#   - Versioning enabled (audit trail)
#   - Server-side encryption (AES-256)
#   - Lifecycle rule: move to IA after 30 days, delete after 365
#   - Public access blocked
# ══════════════════════════════════════════════════════

# ── S3 Bucket ────────────────────────────────────────
resource "aws_s3_bucket" "event_logs" {
  bucket        = var.s3_bucket_name
  force_destroy = false

  tags = {
    Name = "devops-pipeline-event-logs"
  }
}

# ── Versioning ───────────────────────────────────────
resource "aws_s3_bucket_versioning" "event_logs_versioning" {
  bucket = aws_s3_bucket.event_logs.id

  versioning_configuration {
    status = "Enabled"
  }
}

# ── Server-Side Encryption ──────────────────────────
resource "aws_s3_bucket_server_side_encryption_configuration" "event_logs_sse" {
  bucket = aws_s3_bucket.event_logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = true
  }
}

# ── Block All Public Access ─────────────────────────
resource "aws_s3_bucket_public_access_block" "event_logs_public_access" {
  bucket = aws_s3_bucket.event_logs.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ── Lifecycle Rules ──────────────────────────────────
resource "aws_s3_bucket_lifecycle_configuration" "event_logs_lifecycle" {
  bucket = aws_s3_bucket.event_logs.id

  rule {
    id     = "archive-and-cleanup"
    status = "Enabled"

    # Move to Infrequent Access after 30 days
    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }

    # Move to Glacier after 90 days
    transition {
      days          = 90
      storage_class = "GLACIER"
    }

    # Delete after 365 days
    expiration {
      days = 365
    }

    # Clean up incomplete multipart uploads
    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}
