# ══════════════════════════════════════════════════════
# Terraform — Outputs
# ══════════════════════════════════════════════════════
# After `terraform apply`, copy these values into your
# .env file (or Render dashboard env vars).
# ══════════════════════════════════════════════════════

output "s3_bucket_name" {
  description = "Name of the S3 bucket for event logs. Copy to S3_BUCKET_NAME in .env"
  value       = aws_s3_bucket.event_logs.id
}

output "s3_bucket_arn" {
  description = "ARN of the S3 bucket"
  value       = aws_s3_bucket.event_logs.arn
}

output "sns_topic_arn" {
  description = "ARN of the SNS topic for alerts. Copy to SNS_TOPIC_ARN in .env"
  value       = aws_sns_topic.pipeline_alerts.arn
}

output "sns_topic_name" {
  description = "Name of the SNS topic"
  value       = aws_sns_topic.pipeline_alerts.name
}

output "reminder" {
  description = "Post-apply reminder"
  value       = "⚠️  Check your email (${var.alert_email}) and CONFIRM the SNS subscription!"
}
