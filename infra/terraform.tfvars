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