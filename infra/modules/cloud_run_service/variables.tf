variable "name" {
  description = "Cloud Run service name."
  type        = string
}

variable "project_id" {
  type = string
}

variable "region" {
  type = string
}

variable "image" {
  description = "Fully qualified container image including tag."
  type        = string
}

variable "service_account_id" {
  description = "Account ID for the service's dedicated runtime identity."
  type        = string
}

variable "service_account_display_name" {
  type = string
}

variable "env" {
  description = "Environment variables passed to the container."
  type        = map(string)
  default     = {}
}

variable "cpu" {
  type    = string
  default = "1"
}

variable "memory" {
  type    = string
  default = "512Mi"
}

variable "min_instances" {
  type    = number
  default = 0
}

variable "max_instances" {
  type    = number
  default = 10
}

variable "concurrency" {
  description = "Requests handled simultaneously per instance."
  type        = number
  default     = 8
}

variable "timeout_seconds" {
  type    = number
  default = 300
}

variable "allow_public_access" {
  description = "Whether unauthenticated callers may invoke the service."
  type        = bool
  default     = false
}

variable "labels" {
  type    = map(string)
  default = {}
}