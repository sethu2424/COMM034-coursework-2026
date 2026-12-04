variable "name" {
  description = "Globally unique bucket name."
  type        = string
}

variable "location" {
  description = "Bucket location."
  type        = string
}

variable "labels" {
  description = "Labels applied to the bucket."
  type        = map(string)
  default     = {}
}

variable "storage_class" {
  description = "Storage class for objects in this bucket."
  type        = string
  default     = "STANDARD"
}

variable "versioning_enabled" {
  description = "Whether to retain non-current object versions."
  type        = bool
  default     = false
}

variable "force_destroy" {
  description = "Allow Terraform to delete the bucket even when it still contains objects."
  type        = bool
  default     = false
}