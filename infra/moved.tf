moved {
  from = google_service_account.worker
  to   = module.worker.google_service_account.this
}

moved {
  from = google_cloud_run_v2_service.worker
  to   = module.worker.google_cloud_run_v2_service.this
}

moved {
  from = google_project_iam_member.worker_writes_logs
  to   = module.worker.google_project_iam_member.logs
}