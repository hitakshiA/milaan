resource "aws_kms_key" "own" {
  count                   = var.customer_kms_key_arn == null ? 1 : 0
  description             = "${local.name}: pages, database, disks, logs"
  enable_key_rotation     = true
  deletion_window_in_days = 30
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Sid = "Account", Effect = "Allow", Principal = { AWS = "arn:aws:iam::${data.aws_caller_identity.me.account_id}:root" }, Action = "kms:*", Resource = "*" },
    { Sid = "Logs", Effect = "Allow", Principal = { Service = "logs.${var.region}.amazonaws.com" }, Action = ["kms:Encrypt", "kms:Decrypt", "kms:ReEncrypt*", "kms:GenerateDataKey*", "kms:DescribeKey"], Resource = "*",
    Condition = { ArnLike = { "kms:EncryptionContext:aws:logs:arn" = format(local.arn, "logs", "log-group:/${local.name}/*") } } }
  ] })
}

resource "aws_s3_bucket" "pages" { bucket = "${local.name}-pages-${data.aws_caller_identity.me.account_id}" }
resource "aws_s3_bucket" "weights" { bucket = "${local.name}-weights-${data.aws_caller_identity.me.account_id}" }
resource "aws_s3_bucket" "seals" {
  bucket              = "${local.name}-seals-${data.aws_caller_identity.me.account_id}"
  object_lock_enabled = true
}

locals { buckets = { pages = aws_s3_bucket.pages, weights = aws_s3_bucket.weights, seals = aws_s3_bucket.seals } }

resource "aws_s3_bucket_versioning" "it" {
  for_each = local.buckets
  bucket   = each.value.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "it" {
  for_each = local.buckets
  bucket   = each.value.id
  rule {
    bucket_key_enabled = true
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = local.key
    }
  }
}
resource "aws_s3_bucket_public_access_block" "it" {
  for_each                = local.buckets
  bucket                  = each.value.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_ownership_controls" "it" {
  for_each = local.buckets
  bucket   = each.value.id
  rule { object_ownership = "BucketOwnerEnforced" }
}
resource "aws_s3_bucket_policy" "it" {
  for_each   = local.buckets
  bucket     = each.value.id
  depends_on = [aws_s3_bucket_public_access_block.it]
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Sid = "OnlyTLS", Effect = "Deny", Principal = "*", Action = "s3:*", Resource = [each.value.arn, "${each.value.arn}/*"], Condition = { Bool = { "aws:SecureTransport" = "false" } } }
  ] })
}
resource "aws_s3_bucket_object_lock_configuration" "seals" {
  bucket     = aws_s3_bucket.seals.id
  depends_on = [aws_s3_bucket_versioning.it]
  rule {
    default_retention {
      mode = "COMPLIANCE"
      days = var.seal_days
    }
  }
}

resource "aws_cloudwatch_log_group" "it" {
  for_each          = toset(["web", "worker", "migrate", "network"])
  name              = "/${local.name}/${each.key}"
  retention_in_days = 365 # CERT-In asks for 180
  kms_key_id        = local.key
}

resource "aws_ecr_repository" "it" {
  for_each             = toset(["api", "web", "model"])
  name                 = "${local.name}/${each.key}"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration { scan_on_push = true }
  encryption_configuration {
    encryption_type = "KMS"
    kms_key         = local.key
  }
}
