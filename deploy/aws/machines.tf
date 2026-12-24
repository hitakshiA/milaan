locals {
  common = {
    region  = var.region, name = local.name, images = var.images, engine = var.engine, secret = aws_secretsmanager_secret.app.name, kms = local.key, site = var.site,
    db_host = aws_db_instance.it.address, pages = aws_s3_bucket.pages.id, weights = aws_s3_bucket.weights.id, seals = aws_s3_bucket.seals.id, idle = var.idle_minutes
  }
}

resource "aws_instance" "worker" {
  ami                                  = var.gpu_ami
  instance_type                        = var.gpu_type
  subnet_id                            = aws_subnet.private[0].id
  vpc_security_group_ids               = [aws_security_group.part["worker"].id]
  iam_instance_profile                 = aws_iam_instance_profile.it["worker"].name
  instance_initiated_shutdown_behavior = "stop" # it switches itself off when idle, the disk stays
  user_data                            = templatefile("${path.module}/worker.sh.tftpl", local.common)
  user_data_replace_on_change          = true
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 2 # one more than usual: the container has to reach the machine's role
  }
  root_block_device {
    volume_type = "gp3"
    volume_size = 300
    encrypted   = true
    kms_key_id  = local.key
  }
  tags = { Name = "${local.name}-worker" }
  lifecycle { ignore_changes = [ami] }
}

resource "aws_instance" "web" {
  ami                         = var.web_ami
  instance_type               = "t3.medium"
  subnet_id                   = aws_subnet.private[0].id
  vpc_security_group_ids      = [aws_security_group.part["web"].id]
  iam_instance_profile        = aws_iam_instance_profile.it["web"].name
  user_data                   = templatefile("${path.module}/web.sh.tftpl", merge(local.common, { worker_id = aws_instance.worker.id }))
  user_data_replace_on_change = true
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
  }
  root_block_device {
    volume_type = "gp3"
    volume_size = 60
    encrypted   = true
    kms_key_id  = local.key
  }
  tags = { Name = "${local.name}-web" }
  lifecycle { ignore_changes = [ami] }
}

# Makes roles and tables. Run it once after the first apply and at each release:  see the output "migrate"
resource "aws_ecs_cluster" "it" { name = local.name }
resource "aws_ecs_task_definition" "migrate" {
  family                   = "${local.name}-migrate"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 256
  memory                   = 512
  execution_role_arn       = aws_iam_role.it["migrate"].arn
  container_definitions = jsonencode([{
    name        = "migrate", image = var.images.api, command = ["migrate"], essential = true
    environment = [{ name = "MILAAN_ADMIN_URL", value = "postgresql://milaan_admin@${aws_db_instance.it.address}:5432/milaan?sslmode=require" }]
    secrets = [
      { name = "PGPASSWORD", valueFrom = "${aws_db_instance.it.master_user_secret[0].secret_arn}:password::" },
      { name = "MILAAN_APP_PASSWORD", valueFrom = aws_secretsmanager_secret.app.arn }
    ]
    logConfiguration = { logDriver = "awslogs", options = { awslogs-group = aws_cloudwatch_log_group.it["migrate"].name, awslogs-region = var.region, awslogs-stream-prefix = "migrate" } }
  }])
}

output "migrate" {
  value = "aws ecs run-task --region ${var.region} --cluster ${local.name} --launch-type FARGATE --task-definition ${aws_ecs_task_definition.migrate.family} --network-configuration 'awsvpcConfiguration={subnets=[${aws_subnet.private[0].id}],securityGroups=[${aws_security_group.part["migrate"].id}],assignPublicIp=DISABLED}'"
}
output "web_private_address" { value = aws_instance.web.private_ip }
output "worker_id" { value = aws_instance.worker.id }
