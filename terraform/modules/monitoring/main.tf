resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${var.name}"
  retention_in_days = var.retention_days
  kms_key_id        = var.kms_key_arn
  tags              = var.tags

  lifecycle {
    precondition {
      condition     = can(regex("^arn:aws:kms:.+:key/", var.kms_key_arn))
      error_message = "A customer-managed KMS key is required for application logs."
    }
  }
}

output "name" {
  description = "Log group name."
  value       = aws_cloudwatch_log_group.app.name
}

output "stream_arn" {
  description = "ARN pattern for application log streams."
  value       = "${aws_cloudwatch_log_group.app.arn}:log-stream:*"
}
