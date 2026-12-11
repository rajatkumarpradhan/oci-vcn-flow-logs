output "log_group_id" {
  value = oci_logging_log_group.vcn_flows.id
}

output "log_ids" {
  value = oci_logging_log.subnet_flows[*].id
}

output "saved_search_id" {
  value = oci_logging_log_saved_search.rejected_flows.id
}

output "test_surface" {
  value = {
    log_count         = length(oci_logging_log.subnet_flows)
    all_enabled       = alltrue([for l in oci_logging_log.subnet_flows : l.is_enabled])
    log_types         = distinct([for l in oci_logging_log.subnet_flows : l.log_type])
    retention_seconds = distinct([for l in oci_logging_log.subnet_flows : l.retention_duration])
    saved_query       = oci_logging_log_saved_search.rejected_flows.query
  }
}
