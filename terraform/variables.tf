variable "aws_region" {
  type    = string
  default = "eu-central-1"
}

variable "project_name" {
  type    = string
  default = "eks-platform"
}

variable "cluster_name" {
  type    = string
  default = "mikha-eks-cluster"
}

variable "cluster_version" {
  type    = string
  default = "1.31"
}

variable "vpc_cidr" {
  type    = string
  default = "10.0.0.0/16"
}

variable "azs" {
  type    = list(string)
  default = ["eu-central-1a", "eu-central-1b"]
}

variable "public_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  type    = list(string)
  default = ["10.0.11.0/24", "10.0.12.0/24"]
}

variable "node_instance_type" {
  type    = string
  default = "m7i-flex.large"
}

variable "github_repo" {
  description = "GitHub repository in owner/repo format allowed to assume OIDC role"
  type        = string
  default     = "Mikha50/aws-eks-platform"
}

variable "create_github_oidc_provider" {
  description = "Set to false if GitHub OIDC provider already exists in this AWS account"
  type        = bool
  default     = true
}
