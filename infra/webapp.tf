module "webapp" {
  source = "./modules/cloud_run_service"

  name                         = var.webapp.service_name
  project_id                   = var.project_id
  region                       = var.region
  image                        = local.service_image
  service_account_id           = var.webapp.service_account_id
  service_account_display_name = "Text analysis web application identity"
  cpu                          = var.webapp.cpu
  memory                       = var.webapp.memory
  max_instances                = var.webapp.max_instances
  concurrency                  = var.webapp.concurrency
  timeout_seconds              = var.webapp.timeout_seconds
  allow_public_access          = true
  labels                       = merge(var.labels, { component = "webapp" })

  env = {
    APP_MODULE             = "webapp.app:app"
    BATCH_BUCKET           = module.batch_bucket.name
    WORKER_URL             = module.worker.uri
    MAX_PARALLEL_REQUESTS  = tostring(var.webapp.max_parallel_requests)
    WORKER_TIMEOUT_SECONDS = tostring(var.webapp.worker_timeout_seconds)
  }

  depends_on = [google_project_service.enabled]
}

resource "google_storage_bucket_iam_member" "webapp_manages_batch" {
  bucket = module.batch_bucket.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${module.webapp.service_account_email}"
}

resource "google_cloud_run_v2_service_iam_member" "webapp_invokes_worker" {
  project  = var.project_id
  location = module.worker.location
  name     = module.worker.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${module.webapp.service_account_email}"
}