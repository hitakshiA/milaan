# One role per part, each with only what that part does.
locals {
  use_key  = { Effect = "Allow", Action = ["kms:Decrypt", "kms:GenerateDataKey"], Resource = local.key }
  pull     = { Effect = "Allow", Action = ["ecr:BatchGetImage", "ecr:GetDownloadUrlForLayer", "ecr:BatchCheckLayerAvailability"], Resource = [for r in aws_ecr_repository.it : r.arn] }
  login    = { Effect = "Allow", Action = "ecr:GetAuthorizationToken", Resource = "*" }
  pages    = { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject"], Resource = "${aws_s3_bucket.pages.arn}/*" }
  app_pass = { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = aws_secretsmanager_secret.app.arn }
  roles = {
    web = { service = "ec2.amazonaws.com", can = [local.use_key, local.pull, local.login, local.pages, local.app_pass,
      { Effect = "Allow", Action = ["s3:PutObject"], Resource = "${aws_s3_bucket.seals.arn}/web/*" },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.it["web"].arn}:*" },
      { Effect = "Allow", Action = "ec2:StartInstances", Resource = aws_instance.worker.arn } # wakes the GPU machine, can't do anything else to it
    ] }
    worker = { service = "ec2.amazonaws.com", can = [local.use_key, local.pull, local.login, local.pages, local.app_pass,
      { Effect = "Allow", Action = ["s3:GetObject"], Resource = "${aws_s3_bucket.weights.arn}/*" },
      { Effect = "Allow", Action = ["s3:ListBucket"], Resource = aws_s3_bucket.weights.arn },
      { Effect = "Allow", Action = ["s3:PutObject"], Resource = "${aws_s3_bucket.seals.arn}/worker/*" },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.it["worker"].arn}:*" }
    ] }
    # the only role that may read the owner's password. It runs for a minute at each release and has no machine
    migrate = { service = "ecs-tasks.amazonaws.com", can = [local.use_key, local.pull, local.login, local.app_pass,
      { Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = aws_db_instance.it.master_user_secret[0].secret_arn },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.it["migrate"].arn}:*" }
    ] }
    flowlogs = { service = "vpc-flow-logs.amazonaws.com", can = [
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"], Resource = "${aws_cloudwatch_log_group.it["network"].arn}:*" }
    ] }
  }
}

resource "aws_iam_role" "it" {
  for_each = toset(["web", "worker", "migrate", "flowlogs"])
  name     = "${local.name}-${each.key}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{
    Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = { web = "ec2.amazonaws.com", worker = "ec2.amazonaws.com", migrate = "ecs-tasks.amazonaws.com", flowlogs = "vpc-flow-logs.amazonaws.com" }[each.key] }
  }] })
}
resource "aws_iam_role_policy" "it" {
  for_each = local.roles
  name     = "work"
  role     = aws_iam_role.it[each.key].id
  policy   = jsonencode({ Version = "2012-10-17", Statement = each.value.can })
}
resource "aws_iam_role_policy_attachment" "ssm" { # administrators open a session here, with a record of it; there is no SSH
  for_each   = local.parts
  role       = aws_iam_role.it[each.key].name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}
resource "aws_iam_instance_profile" "it" {
  for_each = local.parts
  name     = "${local.name}-${each.key}"
  role     = aws_iam_role.it[each.key].name
}
