output "uploads_bucket" {
  description = "Bucket whose uploads trigger automatic analysis."
  value       = module.uploads_bucket.name
}

output "results_bucket" {
  description = "Bucket that receives analysis results."
  value       = module.results_bucket.name
}

output "batch_bucket" {
  description = "Bucket used by the web application for interactive batches."
  value       = module.batch_bucket.name
}

output "artifact_registry_repository" {
  description = "Image tag prefix for pushing and deploying container images."
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.containers.repository_id}"
}

output "worker_service_url" {
  description = "Private endpoint of the analysis worker."
  value       = module.worker.uri
}

output "webapp_url" {
  description = "Public URL of the batch analysis web application."
  value       = module.webapp.uri
}