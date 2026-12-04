mock_provider "aws" {
  override_during = plan

  mock_data "aws_availability_zones" {
    defaults = { names = ["us-east-1a", "us-east-1b"] }
  }

  mock_resource "aws_ecr_repository" {
    defaults = {
      arn            = "arn:aws:ecr:us-east-1:111122223333:repository/test-platform"
      repository_url = "111122223333.dkr.ecr.us-east-1.amazonaws.com/test-platform"
    }
  }
}

variables {
  name       = "test-platform"
  region     = "us-east-1"
  account_id = "111122223333"
}

run "starter_creates_no_aws_modules" {
  command = plan
  assert {
    condition     = length(module.ecr) == 0 && length(module.ecs) == 0 && length(module.network) == 0
    error_message = "The default input must not produce AWS application resources."
  }
}

run "professional_registry" {
  command = plan
  variables {
    enable_ecr = true
  }
  assert {
    condition     = length(module.ecr) == 1 && length(module.ecs) == 0
    error_message = "ECR can be used without ECS."
  }
}

run "ecs_private_endpoints" {
  command = plan
  variables {
    enable_ecr           = true
    enable_ecs           = true
    create_vpc           = true
    enable_vpc_endpoints = true
    flow_logs_bucket_arn = "arn:aws:s3:::existing-flow-logs"
    kms_key_arn          = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
    image_digest         = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
  }
  assert {
    condition     = length(module.ecs) == 1 && length(module.network) == 1 && length(module.logs) == 1
    error_message = "Private ECS must provision networking and logging."
  }
}

run "invalid_ecs_rejected" {
  command = plan
  variables {
    enable_ecs  = true
    enable_ecr  = true
    kms_key_arn = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
  }
  expect_failures = [terraform_data.configuration]
}

run "ecs_existing_vpc_with_tls_waf" {
  command = plan
  variables {
    enable_ecr           = true
    enable_ecs           = true
    enable_load_balancer = true
    enable_managed_waf   = true
    vpc_id               = "vpc-00112233"
    private_subnet_ids   = ["subnet-00112233", "subnet-00112234"]
    public_subnet_ids    = ["subnet-00223344", "subnet-00223345"]
    alb_ingress_cidrs    = ["192.0.2.0/24"]
    alb_logs_bucket      = "existing-alb-logs"
    waf_logs_arn         = "arn:aws:logs:us-east-1:111122223333:log-group:aws-waf-logs-test"
    certificate_arn      = "arn:aws:acm:us-east-1:111122223333:certificate/00000000-0000-0000-0000-000000000000"
    kms_key_arn          = "arn:aws:kms:us-east-1:111122223333:key/00000000-0000-0000-0000-000000000000"
    image_digest         = "sha256:0000000000000000000000000000000000000000000000000000000000000000"
  }
  assert {
    condition     = length(module.ecs) == 1 && length(module.network) == 0
    error_message = "The existing-VPC ALB and WAF path must leave network ownership external."
  }
}
