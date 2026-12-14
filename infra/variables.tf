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

variable "worker" {
  description = "Configuration for the analysis worker Cloud Run service."
  type = object({
    service_name       = string
    service_account_id = string
    cpu                = string
    memory             = string
    concurrency        = number
    max_instances      = number
    timeout_seconds    = number
    max_input_bytes    = number
  })
}

variable "image_name" {
  description = "Image name within the Artifact Registry repository. Both services run this same image, selected at runtime by APP_MODULE."
  type        = string
}

variable "image_tag" {
  description = "Container image tag to deploy. Supplied by CI at run time, not from tfvars, because it changes with every commit."
  type        = string
}

variable "eventarc" {
  description = "Configuration for the Cloud Storage event trigger."
  type = object({
    trigger_name       = string
    service_account_id = string
  })
}

variable "webapp" {
  description = "Configuration for the batch analysis web application."
  type = object({
    service_name           = string
    service_account_id     = string
    cpu                    = string
    memory                 = string
    max_instances          = number
    concurrency            = number
    timeout_seconds        = number
    max_parallel_requests  = number
    worker_timeout_seconds = number
  })
}

variable "firestore" {
  description = "Cloud-native database holding the analysis cache."
  type = object({
    database_id = string
    location    = string
    collection  = string
  })
}

variable "analyser_version" {
  description = "Bumped when analysis logic changes. Cached entries written by an older version are treated as misses."
  type        = string
}