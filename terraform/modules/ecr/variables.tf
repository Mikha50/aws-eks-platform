variable "repository_name" {
  description = "Name of the ECR repository"
  type        = string
}

variable "kms_key_arn" {
  description = "KMS Key ARN for encrypting images at rest"
  type        = string
}
