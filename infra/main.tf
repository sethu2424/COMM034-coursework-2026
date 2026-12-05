locals {
  uploads_bucket_name = "${var.project_id}-uploads"
  results_bucket_name = "${var.project_id}-results"
}

module "uploads_bucket" {
  source = "./modules/bucket"

  name          = local.uploads_bucket_name
  location      = var.region
  labels        = merge(var.labels, { component = "uploads" })
  force_destroy = true

  depends_on = [google_project_service.enabled]
}

module "results_bucket" {
  source = "./modules/bucket"

  name          = local.results_bucket_name
  location      = var.region
  labels        = merge(var.labels, { component = "results" })
  force_destroy = true

  depends_on = [google_project_service.enabled]
}