# Milaan for one customer on AWS. Nothing here has a public address, and there is no SSH: people get in through the customer's own network, administrators through SSM.
# This folder is checked with `terraform fmt` and `terraform validate`. It has not been applied.
terraform {
  required_version = ">= 1.11"
  required_providers {
    aws    = { source = "hashicorp/aws", version = ">= 6.0, < 7.0" }
    random = { source = "hashicorp/random", version = ">= 3.7, < 4.0" }
  }
}

provider "aws" {
  region = var.region
  default_tags { tags = { Project = "milaan", Customer = var.customer } }
}

data "aws_caller_identity" "me" {}
data "aws_availability_zones" "here" {
  state = "available"
  filter {
    name   = "zone-id"
    values = var.zone_ids
  }
}
data "aws_ec2_managed_prefix_list" "s3" { name = "com.amazonaws.${var.region}.s3" }

locals {
  name  = "milaan-${var.customer}"
  key   = var.customer_kms_key_arn != null ? var.customer_kms_key_arn : aws_kms_key.own[0].arn
  arn   = "arn:aws:%s:${var.region}:${data.aws_caller_identity.me.account_id}:%s"
  parts = toset(["web", "worker"])
}
