project_id = "comm034-coursework-2026"
region     = "europe-west2"

labels = {
  project    = "comm034-coursework"
  managed-by = "terraform"
}

project_services = [
  "iam.googleapis.com",
  "artifactregistry.googleapis.com",
  "run.googleapis.com",
  "cloudbuild.googleapis.com",
  "eventarc.googleapis.com",
  "pubsub.googleapis.com",
  "storage.googleapis.com",
  "firestore.googleapis.com",
  "bigquery.googleapis.com",
  "cloudscheduler.googleapis.com",
  "logging.googleapis.com",
]

artifact_registry_repository_id = "text-analysis"

worker = {
  service_name       = "text-analysis-worker"
  service_account_id = "text-analysis-worker"
  image_name         = "worker"
  cpu                = "1"
  memory             = "512Mi"
  max_instances      = 10
  timeout_seconds    = 300
  max_input_bytes    = 10485760
}

eventarc = {
  trigger_name       = "uploads-finalized"
  service_account_id = "eventarc-worker-trigger"
}