output "uploads_bucket" {
  description = "Bucket that receives text files for analysis."
  value       = module.uploads_bucket.name
}

output "results_bucket" {
  description = "Bucket that receives analysis results."
  value       = module.results_bucket.name
}