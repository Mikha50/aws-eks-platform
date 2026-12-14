# Customer Managed Key (CMK) for EKS Secrets encryption, ECR, and Secrets Manager
resource "aws_kms_key" "this" {
  description             = "CMK for ${var.project_name} EKS secrets, ECR, and Secrets Manager"
  deletion_window_in_days = 7 # Minimum allowed by AWS (use 30 in production)
  enable_key_rotation     = true

  tags = {
    Name = "${var.project_name}-kms"
  }
}

resource "aws_kms_alias" "this" {
  name          = "alias/${var.project_name}-kms"
  target_key_id = aws_kms_key.this.key_id
}

# Generate a strong random DB password (never hardcoded in Git)
resource "random_password" "db_password" {
  length           = 20
  special          = true
  override_special = "!@#%&*()-_=+"
}

# Secret container in AWS Secrets Manager encrypted with our KMS key
resource "aws_secretsmanager_secret" "app_db" {
  name                    = "${var.project_name}/db-credentials"
  description             = "Database credentials for ${var.project_name} running on EKS"
  kms_key_id              = aws_kms_key.this.arn
  recovery_window_in_days = 0 # Immediate deletion for lab teardown (use 7-30 in production)

  tags = {
    Name = "${var.project_name}-db-secret"
  }
}

resource "aws_secretsmanager_secret_version" "app_db" {
  secret_id = aws_secretsmanager_secret.app_db.id
  secret_string = jsonencode({
    username = "appuser"
    password = random_password.db_password.result
    dbname   = "appdb"
  })
}
