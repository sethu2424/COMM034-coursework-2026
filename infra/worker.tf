locals {
  worker_image = join("", [
    "${var.region}-docker.pkg.dev/${var.project_id}",
    "/${google_artifact_registry_repository.containers.repository_id}",
    "/${var.worker.image_name}:${var.image_tag}",
  ])
}

resource "google_service_account" "worker" {
  account_id   = var.worker.service_account_id
  display_name = "Text analysis worker runtime identity"
}

resource "google_storage_bucket_iam_member" "worker_reads_uploads" {
  bucket = module.uploads_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_storage_bucket_iam_member" "worker_writes_results" {
  bucket = module.results_bucket.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.worker.email}"
}

resource "google_cloud_run_v2_service" "worker" {
  name     = var.worker.service_name
  location = var.region
  labels   = merge(var.labels, { component = "worker" })

  deletion_protection = false

  template {
    service_account                  = google_service_account.worker.email
    max_instance_request_concurrency = 1
    timeout                          = "${var.worker.timeout_seconds}s"

    scaling {
      min_instance_count = 0
      max_instance_count = var.worker.max_instances
    }

    containers {
      image = local.worker_image

      resources {
        limits = {
          cpu    = var.worker.cpu
          memory = var.worker.memory
        }
      }

      env {
        name  = "RESULTS_BUCKET"
        value = module.results_bucket.name
      }

      env {
        name  = "MAX_INPUT_BYTES"
        value = tostring(var.worker.max_input_bytes)
      }
    }
  }

  depends_on = [google_project_service.enabled]
}

resource "google_project_iam_member" "worker_writes_logs" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.worker.email}"
}