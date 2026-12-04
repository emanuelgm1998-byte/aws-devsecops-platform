module "state" {
  source               = "../modules/state-backend"
  bucket               = var.state_bucket
  access_logs_bucket   = var.access_logs_bucket
  replication_role_arn = var.replication_role_arn
  replica_bucket_arn   = var.replica_bucket_arn
  replica_kms_key_arn  = var.replica_kms_key_arn
  kms_key_arn          = var.kms_key_arn
  tags                 = var.tags
}

module "identity" {
  source                   = "../modules/iam-oidc"
  name                     = var.name
  account_id               = var.account_id
  region                   = var.region
  github_repository        = var.github_repository
  github_branch            = var.github_branch
  deploy_environment       = var.deploy_environment
  existing_provider_arn    = var.existing_provider_arn
  permissions_boundary_arn = var.permissions_boundary_arn
  plan_policy_json         = var.plan_policy_json
  deploy_policy_json       = var.deploy_policy_json
  state_bucket_arn         = module.state.arn
  state_key                = var.state_key
  tags                     = var.tags
}

output "state_bucket" {
  description = "Configure as the workload backend bucket."
  value       = module.state.name
}
output "github_role_arns" {
  description = "Copy to GitHub plan and deployment role variables."
  value       = module.identity.role_arns
}
