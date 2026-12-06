output "artifact_bucket" {
  description = "Name of the artifact bucket"
  value       = aws_s3_bucket.artifacts.bucket
}

output "access_log_bucket" {
  description = "Name of the access log bucket"
  value       = aws_s3_bucket.access_logs.bucket
}

output "kms_key_arn" {
  description = "KMS key used for artifact encryption"
  value       = aws_kms_key.artifacts.arn
}
