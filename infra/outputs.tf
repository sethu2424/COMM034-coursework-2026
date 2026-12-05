output "uploads_bucket" {
  description = "Bucket that receives text files for analysis."
  value       = module.uploads_bucket.name
}

output "results_bucket" {
  description = "Bucket that receives analysis results."
  value       = module.results_bucket.name
}

output "artifact_registry_repository" {
  description = "Image tag prefix for pushing and deploying container images."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.containers.repository_id}"
}

output "worker_service_url" {
  description = "HTTPS endpoint of the analysis worker."
  value       = google_cloud_run_v2_service.worker.uri
}

output "worker_service_account" {
  description = "Runtime identity of the analysis worker."
  value       = google_service_account.worker.email
}