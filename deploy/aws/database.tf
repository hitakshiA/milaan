resource "aws_db_subnet_group" "it" {
  name       = local.name
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_parameter_group" "it" {
  name   = local.name
  family = "postgres17"
  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }
}

resource "aws_db_instance" "it" {
  identifier                      = local.name
  engine                          = "postgres"
  engine_version                  = "17"
  instance_class                  = "db.t4g.small"
  allocated_storage               = 50
  max_allocated_storage           = 500
  storage_type                    = "gp3"
  storage_encrypted               = true
  kms_key_id                      = local.key
  db_name                         = "milaan"
  username                        = "milaan_admin"
  manage_master_user_password     = true # AWS makes and keeps it; Terraform never sees it
  master_user_secret_kms_key_id   = local.key
  multi_az                        = true
  publicly_accessible             = false
  db_subnet_group_name            = aws_db_subnet_group.it.name
  vpc_security_group_ids          = [aws_security_group.database.id]
  parameter_group_name            = aws_db_parameter_group.it.name
  backup_retention_period         = 35
  copy_tags_to_snapshot           = true
  deletion_protection             = true
  skip_final_snapshot             = false
  final_snapshot_identifier       = "${local.name}-last"
  auto_minor_version_upgrade      = true
  enabled_cloudwatch_logs_exports = ["postgresql"]
}

# The app's password: made during apply, handed to Secrets Manager, never written into the Terraform state
ephemeral "random_password" "app" {
  length  = 40
  special = false
}
resource "aws_secretsmanager_secret" "app" {
  name       = "${local.name}/app-password"
  kms_key_id = local.key
}
resource "aws_secretsmanager_secret_version" "app" {
  secret_id                = aws_secretsmanager_secret.app.id
  secret_string_wo         = ephemeral.random_password.app.result
  secret_string_wo_version = 1 # add 1 for a new password, then run the migrate task again
}
