resource "aws_vpc" "it" {
  cidr_block           = var.cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = { Name = local.name }
}

# Private only: no internet gateway, no NAT. Pages can't leave, because there is no road.
resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.it.id
  cidr_block        = cidrsubnet(var.cidr, 4, count.index)
  availability_zone = data.aws_availability_zones.here.names[count.index]
  tags              = { Name = "${local.name}-private-${count.index + 1}" }
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.it.id
  tags   = { Name = local.name }
}

resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

resource "aws_vpc_endpoint" "s3" {
  vpc_id          = aws_vpc.it.id
  service_name    = "com.amazonaws.${var.region}.s3"
  route_table_ids = [aws_route_table.private.id]
  # our own buckets, and the bucket where ECR keeps image layers
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Principal = "*", Action = "s3:*", Resource = flatten([for b in [aws_s3_bucket.pages, aws_s3_bucket.weights, aws_s3_bucket.seals] : [b.arn, "${b.arn}/*"]]) },
    { Effect = "Allow", Principal = "*", Action = "s3:GetObject", Resource = "arn:aws:s3:::prod-${var.region}-starport-layer-bucket/*" }
  ] })
}

resource "aws_vpc_endpoint" "service" {
  for_each            = toset(["ecr.api", "ecr.dkr", "ecs", "ec2", "kms", "logs", "secretsmanager", "ssm", "ssmmessages", "ec2messages"])
  vpc_id              = aws_vpc.it.id
  service_name        = "com.amazonaws.${var.region}.${each.key}"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true
  subnet_ids          = [aws_subnet.private[0].id]
  security_group_ids  = [aws_security_group.endpoints.id]
}

resource "aws_security_group" "endpoints" {
  name        = "${local.name}-endpoints"
  description = "AWS services, reached from inside"
  vpc_id      = aws_vpc.it.id
}
resource "aws_vpc_security_group_ingress_rule" "endpoints" {
  security_group_id = aws_security_group.endpoints.id
  cidr_ipv4         = var.cidr
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}

resource "aws_security_group" "part" {
  for_each    = toset(["web", "worker", "migrate"])
  name        = "${local.name}-${each.key}"
  description = "Milaan ${each.key}"
  vpc_id      = aws_vpc.it.id
}
resource "aws_vpc_security_group_ingress_rule" "people" {
  for_each          = toset(var.customer_cidrs)
  security_group_id = aws_security_group.part["web"].id
  description       = "The customer's people, HTTPS. The only way in; the worker and the model servers have none."
  cidr_ipv4         = each.key
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}
resource "aws_vpc_security_group_egress_rule" "services" {
  for_each                     = aws_security_group.part
  security_group_id            = each.value.id
  referenced_security_group_id = aws_security_group.endpoints.id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
}
resource "aws_vpc_security_group_egress_rule" "s3" {
  for_each          = aws_security_group.part
  security_group_id = each.value.id
  prefix_list_id    = data.aws_ec2_managed_prefix_list.s3.id
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
}
resource "aws_vpc_security_group_egress_rule" "database" {
  for_each                     = aws_security_group.part
  security_group_id            = each.value.id
  referenced_security_group_id = aws_security_group.database.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}

resource "aws_security_group" "database" {
  name        = "${local.name}-database"
  description = "Postgres, from our own parts only"
  vpc_id      = aws_vpc.it.id
}
resource "aws_vpc_security_group_ingress_rule" "database" {
  for_each                     = aws_security_group.part
  security_group_id            = aws_security_group.database.id
  referenced_security_group_id = each.value.id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}

resource "aws_flow_log" "it" {
  vpc_id               = aws_vpc.it.id
  traffic_type         = "ALL"
  log_destination      = aws_cloudwatch_log_group.it["network"].arn
  iam_role_arn         = aws_iam_role.it["flowlogs"].arn
  log_destination_type = "cloud-watch-logs"
}
