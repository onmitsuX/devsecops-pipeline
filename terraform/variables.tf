variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-west-2"
}

variable "name_prefix" {
  description = "Prefix for bucket names and the KMS alias"
  type        = string
  default     = "devsecops-demo"

  validation {
    condition     = can(regex("^[a-z0-9-]{3,30}$", var.name_prefix))
    error_message = "name_prefix must be 3 to 30 lowercase letters, numbers or hyphens."
  }
}

variable "log_retention_days" {
  description = "How long to keep S3 access logs"
  type        = number
  default     = 365
}
