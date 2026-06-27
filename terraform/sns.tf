# ══════════════════════════════════════════════════════
# Terraform — SNS Topic + Email Subscription
# ══════════════════════════════════════════════════════
# Creates an SNS topic for pipeline event notifications.
# Subscribes an email address that receives alerts on
# every push, PR, or deployment event.
#
# IMPORTANT: After `terraform apply`, check the email
# inbox and CONFIRM the SNS subscription link.
# ══════════════════════════════════════════════════════

# ── SNS Topic ────────────────────────────────────────
resource "aws_sns_topic" "pipeline_alerts" {
  name         = "devops-pipeline-alerts"
  display_name = "DevOps Pipeline Alerts"

  tags = {
    Name = "devops-pipeline-alerts"
  }
}

# ── SNS Topic Policy ────────────────────────────────
resource "aws_sns_topic_policy" "pipeline_alerts_policy" {
  arn = aws_sns_topic.pipeline_alerts.arn

  policy = jsonencode({
    Version = "2012-10-17"
    Id      = "PipelineAlertsPolicy"
    Statement = [
      {
        Sid       = "AllowPublishFromApp"
        Effect    = "Allow"
        Principal = "*"
        Action    = "SNS:Publish"
        Resource  = aws_sns_topic.pipeline_alerts.arn
        Condition = {
          StringEquals = {
            "AWS:SourceOwner" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

# ── Get current AWS account ID ──────────────────────
data "aws_caller_identity" "current" {}

# ── Email Subscription ──────────────────────────────
resource "aws_sns_topic_subscription" "email_alert" {
  topic_arn = aws_sns_topic.pipeline_alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email

  # Note: Email subscriptions require manual confirmation.
  # After `terraform apply`, check your inbox and click
  # the "Confirm subscription" link from AWS.
}
