data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  zones = {
    for index, zone in slice(data.aws_availability_zones.available.names, 0, 2) : tostring(index) => zone
  }
}

resource "aws_vpc" "app" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true
  tags                 = merge(var.tags, { Name = var.name })
}

resource "aws_default_security_group" "restricted" {
  vpc_id = aws_vpc.app.id
  tags   = merge(var.tags, { Name = "${var.name}-default-deny" })
}

resource "aws_flow_log" "managed_vpc" {
  vpc_id               = aws_vpc.app.id
  traffic_type         = "ALL"
  log_destination_type = "s3"
  log_destination      = "${var.flow_logs_bucket_arn}/${var.name}/"
  tags                 = var.tags

  lifecycle {
    precondition {
      condition     = can(regex("^arn:aws:s3:::[a-z0-9][a-z0-9.-]+$", var.flow_logs_bucket_arn))
      error_message = "Provide the approved S3 flow-log destination for a managed VPC."
    }
  }
}

resource "aws_subnet" "private" {
  for_each          = local.zones
  vpc_id            = aws_vpc.app.id
  availability_zone = each.value
  cidr_block        = cidrsubnet(var.vpc_cidr, 3, tonumber(each.key))
  tags              = merge(var.tags, { Name = "${var.name}-private-${each.value}" })
}

resource "aws_subnet" "public" {
  for_each                = var.public || var.nat ? local.zones : {}
  vpc_id                  = aws_vpc.app.id
  availability_zone       = each.value
  cidr_block              = cidrsubnet(var.vpc_cidr, 3, tonumber(each.key) + 4)
  map_public_ip_on_launch = false
  tags                    = merge(var.tags, { Name = "${var.name}-public-${each.value}" })
}

resource "aws_internet_gateway" "public" {
  count  = var.public || var.nat ? 1 : 0
  vpc_id = aws_vpc.app.id
  tags   = var.tags
}

resource "aws_route_table" "public" {
  count  = var.public || var.nat ? 1 : 0
  vpc_id = aws_vpc.app.id
  tags   = var.tags
}

resource "aws_route" "public" {
  count                  = var.public || var.nat ? 1 : 0
  route_table_id         = aws_route_table.public[0].id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.public[0].id
}

resource "aws_route_table_association" "public" {
  for_each       = aws_subnet.public
  subnet_id      = each.value.id
  route_table_id = aws_route_table.public[0].id
}

resource "aws_eip" "nat" {
  for_each = var.nat ? local.zones : {}
  domain   = "vpc"
  tags     = var.tags
}

resource "aws_nat_gateway" "outbound" {
  for_each      = aws_eip.nat
  allocation_id = each.value.id
  subnet_id     = aws_subnet.public[each.key].id
  tags          = var.tags
  depends_on    = [aws_internet_gateway.public]
}

resource "aws_route_table" "private" {
  for_each = local.zones
  vpc_id   = aws_vpc.app.id
  tags     = var.tags
}

resource "aws_route" "nat" {
  for_each               = aws_nat_gateway.outbound
  route_table_id         = aws_route_table.private[each.key].id
  destination_cidr_block = "0.0.0.0/0"
  nat_gateway_id         = each.value.id
}

resource "aws_route_table_association" "private" {
  for_each       = aws_subnet.private
  subnet_id      = each.value.id
  route_table_id = aws_route_table.private[each.key].id
}

resource "aws_security_group" "endpoints" {
  count       = var.endpoints ? 1 : 0
  name        = "${var.name}-endpoints"
  description = "Private interface endpoint TLS"
  vpc_id      = aws_vpc.app.id
  tags        = var.tags
}

resource "aws_vpc_security_group_ingress_rule" "endpoint" {
  count             = var.endpoints ? 1 : 0
  security_group_id = aws_security_group.endpoints[0].id
  cidr_ipv4         = var.vpc_cidr
  ip_protocol       = "tcp"
  from_port         = 443
  to_port           = 443
  description       = "TLS from workloads within the platform VPC"
}

resource "aws_vpc_endpoint" "interface" {
  for_each            = var.endpoints ? toset(["ecr.api", "ecr.dkr", "logs"]) : toset([])
  vpc_id              = aws_vpc.app.id
  service_name        = "com.amazonaws.${var.region}.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = values(aws_subnet.private)[*].id
  private_dns_enabled = true
  security_group_ids  = [aws_security_group.endpoints[0].id]
  tags                = var.tags
}

resource "aws_vpc_endpoint" "s3" {
  count             = var.endpoints ? 1 : 0
  vpc_id            = aws_vpc.app.id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = values(aws_route_table.private)[*].id
  tags              = var.tags
}

output "vpc_id" {
  description = "Managed VPC ID."
  value       = aws_vpc.app.id
}
output "private_subnet_ids" {
  description = "Task subnets."
  value       = values(aws_subnet.private)[*].id
}
output "public_subnet_ids" {
  description = "Public ALB or NAT subnets."
  value       = values(aws_subnet.public)[*].id
}
