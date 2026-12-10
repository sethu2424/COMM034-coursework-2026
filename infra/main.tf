locals {
  uploads_bucket_name = "${var.project_id}-uploads"
  results_bucket_name = "${var.project_id}-results"
  batch_bucket_name   = "${var.project_id}-batch"

  service_image = join("", [
    "${var.region}-docker.pkg.dev/${var.project_id}",
    "/${google_artifact_registry_repository.containers.repository_id}",
    "/${var.image_name}:${var.image_tag}",
  ])
}

module "batch_bucket" {
  source = "./modules/bucket"

  name          = local.batch_bucket_name
  location      = var.region
  labels        = merge(var.labels, { component = "batch" })
  force_destroy = true

  depends_on = [google_project_service.enabled]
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