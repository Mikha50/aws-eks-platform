output "cluster_name" {
  value = module.eks.cluster_name
}

output "ecr_repository_url" {
  value = module.ecr.repository_url
}

output "alb_controller_role_arn" {
  value = module.eks.alb_controller_role_arn
}

output "external_secrets_role_arn" {
  value = module.eks.external_secrets_role_arn
}

output "github_actions_role_arn" {
  value = aws_iam_role.github_actions.arn
}

output "secret_name" {
  value = module.security.secret_name
}
