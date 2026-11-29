output "cluster_name" {
  value = module.eks.cluster_name
}

output "ecr_repository_url" {
  value = aws_ecr_repository.api.repository_url
}

output "db_endpoint" {
  value = module.db.db_instance_address
}

output "db_master_secret_arn" {
  description = "Secrets Manager secret with the generated database password"
  value       = module.db.db_instance_master_user_secret_arn
}

output "github_actions_role_arn" {
  description = "Set this as the AWS_DEPLOY_ROLE_ARN repository variable"
  value       = aws_iam_role.github_actions.arn
}
