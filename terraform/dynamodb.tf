# DynamoDB Table — Stores daily top mover results

resource "aws_dynamodb_table" "stock_movers" {
  name         = "${var.project_name}-daily-movers"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "Date"

  attribute {
    name = "Date"
    type = "S"
  }

  tags = {
    Name = "${var.project_name}-daily-movers"
  }
}