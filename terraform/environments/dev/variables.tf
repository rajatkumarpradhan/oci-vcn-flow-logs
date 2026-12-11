variable "tenancy_ocid" {
  type = string
}

variable "region" {
  type    = string
  default = "ap-mumbai-1"
}

variable "compartment_ocid" {
  type = string
}

variable "subnet_ids" {
  type = list(string)
}

variable "retention_days" {
  type    = number
  default = 90
}
