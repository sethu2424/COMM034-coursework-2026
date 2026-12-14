module "worker" {
  source = "./modules/cloud_run_service"

  name                         = var.worker.service_name
  project_id                   = var.project_id
  region                       = var.region
  image                        = local.service_image
  service_account_id           = var.worker.service_account_id
  service_account_display_name = "Text analysis worker runtime identity"
  cpu                          = var.worker.cpu
  memory                       = var.worker.memory
  max_instances                = var.worker.max_instances
  concurrency                  = var.worker.concurrency
  timeout_seconds              = var.worker.timeout_seconds
  allow_public_access          = false
  labels                       = merge(var.labels, { component = "worker" })

  env = {
    APP_MODULE           = "worker.app:app"
    RESULTS_BUCKET       = module.results_bucket.name
    MAX_INPUT_BYTES      = tostring(var.worker.max_input_bytes)
    FIRESTORE_DATABASE   = var.firestore.database_id
    FIRESTORE_COLLECTION = var.firestore.collection
    ANALYSER_VERSION     = var.analyser_version
  }

  depends_on = [google_project_service.enabled, google_firestore_database.cache]
}

resource "google_storage_bucket_iam_member" "worker_reads_uploads" {
  bucket = module.uploads_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${module.worker.service_account_email}"
}

resource "google_storage_bucket_iam_member" "worker_reads_batch" {
  bucket = module.batch_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${module.worker.service_account_email}"
}

resource "google_storage_bucket_iam_member" "worker_writes_results" {
  bucket = module.results_bucket.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${module.worker.service_account_email}"
}

