# ══════════════════════════════════════════════════════
# Terraform — Provider Configuration
# ══════════════════════════════════════════════════════
# Configures the AWS provider and required Terraform version.
# Credentials are read from environment variables:
#   AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY
# ══════════════════════════════════════════════════════

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "devops-pipeline-visualizer"
      ManagedBy   = "terraform"
      Environment = "production"
    }
  }
}
