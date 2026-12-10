data "google_storage_project_service_account" "gcs" {}

resource "google_project_iam_member" "gcs_publishes_to_pubsub" {
  project = var.project_id
  role    = "roles/pubsub.publisher"
  member  = "serviceAccount:${data.google_storage_project_service_account.gcs.email_address}"
}

resource "google_service_account" "eventarc" {
  account_id   = var.eventarc.service_account_id
  display_name = "Eventarc trigger identity for the analysis worker"

  depends_on = [google_project_service.enabled]
}

resource "google_project_iam_member" "eventarc_receives_events" {
  project = var.project_id
  role    = "roles/eventarc.eventReceiver"
  member  = "serviceAccount:${google_service_account.eventarc.email}"
}

resource "google_cloud_run_v2_service_iam_member" "eventarc_invokes_worker" {
  project  = var.project_id
  location = google_cloud_run_v2_service.worker.location
  name     = google_cloud_run_v2_service.worker.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.eventarc.email}"
}

resource "google_eventarc_trigger" "uploads" {
  name     = var.eventarc.trigger_name
  location = var.region
  labels   = merge(var.labels, { component = "trigger" })

  matching_criteria {
    attribute = "type"
    value     = "google.cloud.storage.object.v1.finalized"
  }

  matching_criteria {
    attribute = "bucket"
    value     = module.uploads_bucket.name
  }

  destination {
    cloud_run_service {
      service = google_cloud_run_v2_service.worker.name
      region  = var.region
      path    = "/"
    }
  }

  service_account = google_service_account.eventarc.email

  depends_on = [
    google_project_service.enabled,
    google_project_iam_member.gcs_publishes_to_pubsub,
    google_project_iam_member.eventarc_receives_events,
  ]
}