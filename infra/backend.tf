terraform {
  required_version = ">= 1.9.0"

  backend "gcs" {
    # Backend config is read before variables are loaded, so this value
    # cannot be parameterised.
    bucket = "comm034-coursework-2026-tfstate"
    prefix = "infra"
  }
}