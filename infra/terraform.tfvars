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

image_name = "text-analysis"

worker = {
  service_name       = "text-analysis-worker"
  service_account_id = "text-analysis-worker"
  cpu                = "1"
  memory             = "512Mi"
  # One request per instance: this is what forces horizontal scale-out
  # rather than threads inside a single container. Changing it breaks
  # the parallelism A3 demonstrates.
  concurrency        = 1
  max_instances      = 10
  timeout_seconds    = 300
  max_input_bytes    = 10485760
}

eventarc = {
  trigger_name       = "uploads-finalized"
  service_account_id = "eventarc-worker-trigger"
}

webapp = {
  service_name           = "text-analysis-webapp"
  service_account_id     = "text-analysis-webapp"
  cpu                    = "1"
  memory                 = "512Mi"
  max_instances          = 3
  concurrency            = 8
  timeout_seconds        = 300
  max_parallel_requests  = 10
  worker_timeout_seconds = 120
}


firestore = {
  database_id = "(default)"
  location    = "europe-west2"
  collection  = "analysis-cache"
}

analyser_version = "1"