mock_provider "oci" {}

variables {
  tenancy_ocid     = "ocid1.tenancy.oc1..tftestplaceholder"
  compartment_ocid = "ocid1.compartment.oc1..tftestplaceholder"
  subnet_ids       = ["ocid1.subnet.oc1.ap-mumbai-1.tftestplaceholder", "ocid1.subnet.oc1.ap-mumbai-1.tftestplaceholder2"]
}

run "one_flow_log_per_subnet" {
  command = apply

  assert {
    condition     = output.flow_surface.log_count == 2
    error_message = "Every subnet passed in should get its own flow log."
  }

  assert {
    condition     = output.flow_surface.all_enabled
    error_message = "Flow logs must be enabled or nothing is captured."
  }

  assert {
    condition     = length(output.flow_surface.log_types) == 1 && one(output.flow_surface.log_types) == "SERVICE"
    error_message = "Flow logs are service logs."
  }

  assert {
    condition     = one(output.flow_surface.retention_seconds) == 90 * 86400
    error_message = "Retention must be the requested number of days in seconds."
  }

  assert {
    condition     = can(regex("REJECT", output.flow_surface.saved_query))
    error_message = "The saved search should focus on rejected flows."
  }
}

run "retention_is_configurable" {
  command = apply

  variables {
    retention_days = 30
  }

  assert {
    condition     = one(output.flow_surface.retention_seconds) == 30 * 86400
    error_message = "A shorter retention must reach the log."
  }
}
