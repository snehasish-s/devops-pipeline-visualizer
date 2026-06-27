# ══════════════════════════════════════════════════════
# Terraform — Input Variables
# ══════════════════════════════════════════════════════

variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "s3_bucket_name" {
  description = "Name of the S3 bucket to store event JSON logs. Must be globally unique."
  type        = string
  default     = "devops-pipeline-visualizer-logs"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.s3_bucket_name))
    error_message = "S3 bucket name must be 3-63 chars, lowercase letters, numbers, hyphens, and periods only."
  }
}

variable "alert_email" {
  description = "Email address to receive SNS pipeline alert notifications. Must confirm subscription after terraform apply."
  type        = string

  validation {
    condition     = can(regex("^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$", var.alert_email))
    error_message = "Must be a valid email address."
  }
}
