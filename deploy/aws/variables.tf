variable "customer" {
  type        = string
  description = "Short name, small letters and digits. One copy of this folder's state per customer."
  validation {
    condition     = can(regex("^[a-z0-9-]{2,20}$", var.customer))
    error_message = "Use 2 to 20 small letters, digits or dashes."
  }
}
variable "region" {
  type    = string
  default = "ap-south-1"
}
variable "zone_ids" {
  type        = list(string)
  default     = ["aps1-az1", "aps1-az3"]
  description = "Two zones. The first must offer the GPU machine."
}
variable "cidr" {
  type    = string
  default = "10.70.0.0/20"
}
variable "customer_cidrs" {
  type        = list(string)
  description = "Where the customer's people come from: their VPN or office network, joined to this one. Private ranges only."
  validation {
    condition     = length(var.customer_cidrs) > 0 && !contains(var.customer_cidrs, "0.0.0.0/0")
    error_message = "Name the customer's private ranges. The whole internet is not one of them."
  }
}
variable "site" {
  type        = string
  description = "Host name of the screens inside the customer's network, for example milaan.office.internal"
}
variable "customer_kms_key_arn" {
  type        = string
  default     = null
  description = "The customer's own key. Empty: a key is made here. A given key must allow this account's roles and CloudWatch Logs in its policy."
}
variable "images" {
  type        = object({ api = string, web = string, model = string })
  description = "Image digests in this account's ECR, like <account>.dkr.ecr.<region>.amazonaws.com/milaan-x/api@sha256:..."
}
variable "engine" {
  type        = string
  description = "MILAAN_ENGINE, package.module:Class"
}
variable "gpu_type" {
  type    = string
  default = "g7e.2xlarge"
}
variable "gpu_ami" {
  type        = string
  description = "An Amazon Linux 2023 machine image with NVIDIA driver, container toolkit, Docker and the AWS command line"
}
variable "web_ami" {
  type        = string
  description = "An Amazon Linux 2023 machine image with Docker and the AWS command line. The machines have no internet, so nothing can be installed later."
}
variable "idle_minutes" {
  type    = number
  default = 15
}
variable "seal_days" {
  type        = number
  default     = 2920
  description = "How long nobody, not even an administrator, can remove a written seal"
}
