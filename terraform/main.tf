module "vpc" {
  source = "./modules/vpc"

  project_name         = var.project_name
  cluster_name         = var.cluster_name
  vpc_cidr             = var.vpc_cidr
  azs                  = var.azs
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
}

module "security" {
  source = "./modules/security"

  project_name = var.project_name
}

module "ecr" {
  source = "./modules/ecr"

  repository_name = "${var.project_name}-app"
  kms_key_arn     = module.security.kms_key_arn
}

module "eks" {
  source = "./modules/eks"

  project_name       = var.project_name
  cluster_name       = var.cluster_name
  cluster_version    = var.cluster_version
  private_subnet_ids = module.vpc.private_subnet_ids
  kms_key_arn        = module.security.kms_key_arn
  secret_arn         = module.security.secret_arn
  node_instance_type = var.node_instance_type
}

# CloudWatch SNS Topic & Alarm for EKS Control Plane / Node Monitoring
resource "aws_sns_topic" "alerts" {
  name = "${var.project_name}-eks-alerts"
}

resource "aws_cloudwatch_metric_alarm" "eks_api_errors" {
  alarm_name          = "${var.cluster_name}-apiserver-5xx"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 2
  metric_name         = "apiserver_request_total"
  namespace           = "ContainerInsights"
  period              = 300
  statistic           = "Sum"
  threshold           = 10
  alarm_description   = "Alert when EKS cluster experiences elevated API server activity/errors"
  treat_missing_data  = "notBreaching"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}
