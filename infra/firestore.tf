resource "google_firestore_database" "cache" {
  project     = var.project_id
  name        = var.firestore.database_id
  location_id = var.firestore.location
  type        = "FIRESTORE_NATIVE"

  delete_protection_state = "DELETE_PROTECTION_DISABLED"
  deletion_policy         = "DELETE"

  depends_on = [google_project_service.enabled]
}

resource "google_project_iam_member" "worker_uses_firestore" {
  project = var.project_id
  role    = "roles/datastore.user"
  member  = "serviceAccount:${module.worker.service_account_email}"
}