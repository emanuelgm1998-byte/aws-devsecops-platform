mock_provider "aws" {
  override_during = plan
  mock_resource "aws_s3_bucket" {
    defaults = {
      arn = "arn:aws:s3:::platform-example-state"
    }
  }
}

variables {
  region                   = "us-east-1"
  name                     = "test-platform"
  account_id               = "111122223333"
  state_bucket             = "platform-example-state"
  access_logs_bucket       = "platform-existing-audit-logs"
  state_key                = "test-platform/terraform.tfstate"
  github_repository        = "example/platform"
  deploy_environment       = "production"
  existing_provider_arn    = "arn:aws:iam::111122223333:oidc-provider/token.actions.githubusercontent.com"
  permissions_boundary_arn = "arn:aws:iam::111122223333:policy/platform-boundary"
  plan_policy_json         = "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"ecr:DescribeRepositories\",\"Resource\":\"arn:aws:ecr:us-east-1:111122223333:repository/test-platform\"}]}"
  deploy_policy_json       = "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"ecr:CreateRepository\",\"Resource\":\"arn:aws:ecr:us-east-1:111122223333:repository/test-platform\"}]}"
}

run "separate_roles_and_state" {
  command = plan
  assert {
    condition     = toset(keys(output.github_role_arns)) == toset(["deploy", "plan", "publish"])
    error_message = "Plan and deploy must use separate roles."
  }
  assert {
    condition     = output.state_bucket == "platform-example-state"
    error_message = "The bootstrap must provide the protected state bucket."
  }
}
