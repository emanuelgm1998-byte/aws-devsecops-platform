resource "aws_ecr_repository" "app" {
  name                 = var.name
  image_tag_mutability = "IMMUTABLE"
  force_delete         = false
  tags                 = var.tags

  encryption_configuration {
    encryption_type = var.kms_key_arn == "" ? "AES256" : "KMS"
    kms_key         = var.kms_key_arn == "" ? null : var.kms_key_arn
  }

  image_scanning_configuration {
    scan_on_push = true
  }
}

output "url" {
  description = "ECR repository URL."
  value       = aws_ecr_repository.app.repository_url
}

output "arn" {
  description = "ECR repository ARN."
  value       = aws_ecr_repository.app.arn
}
