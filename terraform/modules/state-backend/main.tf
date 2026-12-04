resource "aws_s3_bucket" "state" {
  bucket        = var.bucket
  force_destroy = false
  tags          = var.tags

  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_ownership_controls" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    bucket_key_enabled = var.kms_key_arn != ""
    apply_server_side_encryption_by_default {
      sse_algorithm     = var.kms_key_arn == "" ? "AES256" : "aws:kms"
      kms_master_key_id = var.kms_key_arn == "" ? null : var.kms_key_arn
    }
  }
}

resource "aws_s3_bucket_logging" "state" {
  bucket        = aws_s3_bucket.state.id
  target_bucket = var.access_logs_bucket
  target_prefix = "${var.bucket}/access/"

  lifecycle {
    precondition {
      condition     = var.access_logs_bucket != "" && var.access_logs_bucket != var.bucket
      error_message = "Use a distinct, approved S3 destination for state access logs."
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "state" {
  bucket = aws_s3_bucket.state.id

  rule {
    id     = "retain-current-and-age-out-history"
    status = "Enabled"
    filter {}

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }

    noncurrent_version_expiration {
      noncurrent_days = 180
    }
  }

  depends_on = [aws_s3_bucket_versioning.state]
}

resource "aws_s3_bucket_notification" "state" {
  bucket      = aws_s3_bucket.state.id
  eventbridge = true
}

resource "aws_s3_bucket_replication_configuration" "state" {
  count  = var.replica_bucket_arn != "" ? 1 : 0
  bucket = aws_s3_bucket.state.id
  role   = var.replication_role_arn

  rule {
    id     = "terraform-state"
    status = "Enabled"
    filter {}
    delete_marker_replication {
      status = "Disabled"
    }

    destination {
      bucket = var.replica_bucket_arn
      dynamic "encryption_configuration" {
        for_each = var.replica_kms_key_arn == "" ? [] : [var.replica_kms_key_arn]
        content {
          replica_kms_key_id = encryption_configuration.value
        }
      }
    }

    dynamic "source_selection_criteria" {
      for_each = var.kms_key_arn == "" ? [] : [var.kms_key_arn]
      content {
        sse_kms_encrypted_objects {
          status = "Enabled"
        }
      }
    }
  }

  lifecycle {
    precondition {
      condition     = var.replication_role_arn != "" && (var.kms_key_arn == "" || var.replica_kms_key_arn != "")
      error_message = "Replica configuration requires the replication role and a replica key for KMS state."
    }
  }

  depends_on = [aws_s3_bucket_versioning.state]
}

resource "aws_s3_bucket_policy" "state" {
  bucket = aws_s3_bucket.state.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.state.arn, "${aws_s3_bucket.state.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

output "arn" {
  description = "Protected state bucket ARN."
  value       = aws_s3_bucket.state.arn
}
output "name" {
  description = "Protected state bucket name."
  value       = aws_s3_bucket.state.bucket
}
