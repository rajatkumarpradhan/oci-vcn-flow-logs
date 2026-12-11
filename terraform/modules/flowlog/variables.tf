variable "compartment_ocid" {
  type = string
}

variable "subnet_ids" {
  type        = list(string)
  description = "Subnets to capture flows for."
}

variable "retention_days" {
  type    = number
  default = 90
}

variable "capture_filter" {
  type        = string
  default     = "action = 'REJECT'"
  description = "Filter expression applied before a flow record is written."
}
