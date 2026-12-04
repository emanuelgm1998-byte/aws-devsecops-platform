resource "terraform_data" "configuration" {
  input = var.name
  lifecycle {
    precondition {
      condition = (
        !var.enable_ecs ||
        (var.enable_ecr && var.kms_key_arn != "" && can(regex("^sha256:[0-9a-f]{64}$", var.image_digest)) &&
          (var.create_vpc ? (var.enable_nat_gateway || var.enable_vpc_endpoints) :
        (var.vpc_id != "" && length(var.private_subnet_ids) > 0)))
      )
      error_message = "ECS requires ECR, an immutable image digest, and viable private networking."
    }
    precondition {
      condition     = !var.enable_load_balancer || (var.enable_ecs && var.certificate_arn != "" && length(var.alb_ingress_cidrs) > 0 && (var.create_vpc || length(var.public_subnet_ids) >= 2))
      error_message = "ALB requires ECS, a certificate, CIDRs and public subnets."
    }
    precondition {
      condition     = (!var.create_vpc || var.vpc_id == "") && (var.create_vpc || (!var.enable_nat_gateway && !var.enable_vpc_endpoints))
      error_message = "Managed networking and user-supplied networking must remain separate."
    }
  }
}

module "ecr" {
  count       = var.enable_ecr ? 1 : 0
  source      = "../modules/ecr"
  name        = var.name
  kms_key_arn = var.kms_key_arn
  tags        = var.tags
}

module "network" {
  count                = var.create_vpc ? 1 : 0
  source               = "../modules/networking"
  name                 = var.name
  region               = var.region
  vpc_cidr             = var.vpc_cidr
  public               = var.enable_load_balancer
  nat                  = var.enable_nat_gateway
  endpoints            = var.enable_vpc_endpoints
  flow_logs_bucket_arn = var.flow_logs_bucket_arn
  tags                 = var.tags
}

module "logs" {
  count          = var.enable_ecs ? 1 : 0
  source         = "../modules/monitoring"
  name           = var.name
  retention_days = var.log_retention_days
  kms_key_arn    = var.kms_key_arn
  tags           = var.tags
}

module "ecs" {
  count                = var.enable_ecs ? 1 : 0
  source               = "../modules/ecs"
  name                 = var.name
  region               = var.region
  vpc_id               = var.create_vpc ? module.network[0].vpc_id : var.vpc_id
  private_subnet_ids   = var.create_vpc ? module.network[0].private_subnet_ids : var.private_subnet_ids
  public_subnet_ids    = var.create_vpc ? module.network[0].public_subnet_ids : var.public_subnet_ids
  security_group_ids   = var.security_group_ids
  enable_load_balancer = var.enable_load_balancer
  certificate_arn      = var.certificate_arn
  alb_ingress_cidrs    = var.alb_ingress_cidrs
  alb_logs_bucket      = var.alb_logs_bucket
  enable_managed_waf   = var.enable_managed_waf
  waf_logs_arn         = var.waf_logs_arn
  image_uri            = var.enable_ecr ? "${module.ecr[0].url}@${var.image_digest}" : ""
  ecr_arn              = var.enable_ecr ? module.ecr[0].arn : ""
  log_group            = module.logs[0].name
  log_stream_arn       = module.logs[0].stream_arn
  tags                 = var.tags

  depends_on = [terraform_data.configuration, module.network]
}

output "ecr_repository_url" {
  description = "Optional image registry destination."
  value       = try(module.ecr[0].url, null)
}
output "ecs" {
  description = "Optional ECS runtime outputs."
  value       = try({ cluster = module.ecs[0].cluster, service = module.ecs[0].service, alb_dns = module.ecs[0].alb_dns }, null)
}
output "external_cloudtrail_arn" {
  description = "Optional external trail checked during cloud pre-plan."
  value       = var.cloudtrail_arn != "" ? var.cloudtrail_arn : null
}
