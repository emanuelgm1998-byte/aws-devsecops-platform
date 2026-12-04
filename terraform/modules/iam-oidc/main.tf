resource "aws_iam_openid_connect_provider" "github" {
  count          = var.existing_provider_arn == "" ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
  tags           = var.tags
}

locals {
  provider_arn = var.existing_provider_arn == "" ? aws_iam_openid_connect_provider.github[0].arn : var.existing_provider_arn
  subjects = {
    plan    = "repo:${var.github_repository}:ref:refs/heads/${var.github_branch}"
    deploy  = "repo:${var.github_repository}:environment:${var.deploy_environment}"
    publish = "repo:${var.github_repository}:environment:${var.deploy_environment}"
  }
  state_arn = "${var.state_bucket_arn}/${var.state_key}"
}

resource "aws_iam_role" "github" {
  for_each             = local.subjects
  name                 = "${var.name}-${each.key}"
  max_session_duration = 3600
  permissions_boundary = var.permissions_boundary_arn
  tags                 = var.tags

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Action    = "sts:AssumeRoleWithWebIdentity"
      Principal = { Federated = local.provider_arn }
      Condition = { StringEquals = {
        "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
        "token.actions.githubusercontent.com:sub" = each.value
      } }
    }]
  })

  lifecycle {
    precondition {
      condition     = can(regex("^[0-9]{12}$", var.account_id)) && local.provider_arn == "arn:aws:iam::${var.account_id}:oidc-provider/token.actions.githubusercontent.com"
      error_message = "Use the GitHub OIDC provider from the declared AWS account."
    }
    precondition {
      condition     = can(regex("^arn:aws:iam::${var.account_id}:policy/[A-Za-z0-9_+=,.@/-]+$", var.permissions_boundary_arn))
      error_message = "A customer-managed permissions boundary in the declared account is required."
    }
    precondition {
      condition     = !strcontains(each.value, "*") && !strcontains(each.value, "?")
      error_message = "Exact GitHub subjects are required."
    }
  }
}

resource "aws_iam_role_policy" "state" {
  for_each = { for key, role in aws_iam_role.github : key => role if key != "publish" }
  name     = "state-and-lock"
  role     = each.value.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "s3:ListBucket", Resource = var.state_bucket_arn, Condition = { StringEquals = { "s3:prefix" = [var.state_key, "${var.state_key}.tflock"] } } },
      { Effect = "Allow", Action = each.key == "plan" ? ["s3:GetObject"] : ["s3:GetObject", "s3:PutObject"], Resource = local.state_arn },
      { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], Resource = "${local.state_arn}.tflock" }
    ]
  })
}

resource "aws_iam_role_policy" "workload" {
  for_each = { for key, role in aws_iam_role.github : key => role if key != "publish" }
  name     = "workload"
  role     = each.value.id
  policy   = each.key == "plan" ? var.plan_policy_json : var.deploy_policy_json

  lifecycle {
    precondition {
      condition = each.key != "plan" || try(alltrue(flatten([
        for statement in jsondecode(var.plan_policy_json).Statement : [
          for action in try(tolist(statement.Action), [tostring(statement.Action)]) :
          can(regex("^(ec2|ecr|ecs|logs|elasticloadbalancing|iam|kms|cloudtrail|tag|wafv2):(Get|List|Describe)[A-Za-z0-9]+$", action))
        ] if statement.Effect == "Allow"
      ])), false)
      error_message = "The plan policy may only allow explicit read actions for supported AWS services."
    }
  }
}

resource "aws_iam_role_policy" "publish" {
  name = "signed-registry-publication"
  role = aws_iam_role.github["publish"].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" },
      {
        Effect   = "Allow"
        Action   = ["ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage", "ecr:CompleteLayerUpload", "ecr:DescribeImages", "ecr:GetDownloadUrlForLayer", "ecr:InitiateLayerUpload", "ecr:ListImages", "ecr:PutImage", "ecr:UploadLayerPart"]
        Resource = "arn:aws:ecr:${var.region}:${var.account_id}:repository/${var.name}"
      }
    ]
  })
}

output "role_arns" {
  description = "GitHub plan, deploy and artifact publisher role ARNs."
  value       = { for key, role in aws_iam_role.github : key => role.arn }
}
