variable "project_id" {
  description = "Google Cloud project that owns every resource in this configuration."
  type        = string
}

variable "region" {
  description = "Region for all regional resources."
  type        = string
}

variable "labels" {
  description = "Labels applied to every resource that supports them, enabling per-component cost breakdown in the billing console."
  type        = map(string)
  default     = {}
}