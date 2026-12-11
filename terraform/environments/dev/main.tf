module "flowlog" {
  source = "../../modules/flowlog"

  compartment_ocid = var.compartment_ocid
  subnet_ids       = var.subnet_ids
  retention_days   = var.retention_days
}
