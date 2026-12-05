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

variable "project_services" {
  description = "APIs managed by Terraform. The small set Terraform needs in order to run at all is enabled during bootstrap and deliberately excluded."
  type        = list(string)
}

variable "artifact_registry_repository_id" {
  description = "Artifact Registry repository holding the service container images."
  type        = string
}