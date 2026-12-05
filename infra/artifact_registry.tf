resource "google_artifact_registry_repository" "containers" {
  location      = var.region
  repository_id = var.artifact_registry_repository_id
  description   = "Container images for the text analysis service."
  format        = "DOCKER"
  labels        = var.labels

  depends_on = [google_project_service.enabled]
}