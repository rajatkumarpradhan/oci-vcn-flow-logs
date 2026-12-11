resource "oci_logging_log_group" "vcn_flows" {
  compartment_id = var.compartment_ocid
  display_name   = "vcn-flow-logs"

  freeform_tags = {
    project = "oci-vcn-flow-logs"
  }
}

resource "oci_logging_log" "subnet_flows" {
  count              = length(var.subnet_ids)
  display_name       = "flow-${count.index}"
  log_group_id       = oci_logging_log_group.vcn_flows.id
  log_type           = "SERVICE"
  is_enabled         = true
  retention_duration = var.retention_days * 86400

  configuration {
    source {
      category    = "flowlogs"
      resource    = var.subnet_ids[count.index]
      service     = "flowlogs"
      source_type = "OCISERVICE"

      parameters = {
        "srcaddr"  = "true"
        "dstaddr"  = "true"
        "srcport"  = "true"
        "dstport"  = "true"
        "protocol" = "true"
        "action"   = "true"
        "filter"   = var.capture_filter
      }
    }
  }

  freeform_tags = {
    project = "oci-vcn-flow-logs"
  }
}

resource "oci_logging_log_saved_search" "rejected_flows" {
  compartment_id = var.compartment_ocid
  name           = "vcn-rejected-flows"
  query          = "search \"${oci_logging_log_group.vcn_flows.display_name}\" | action = 'REJECT' | stats count() by srcaddr"

  freeform_tags = {
    project = "oci-vcn-flow-logs"
  }
}
