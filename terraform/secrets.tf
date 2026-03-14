# AWS Secrets Manager — Polygon API Key

resource "aws_secretsmanager_secret" "polygon_api_key" {
  name                    = "${var.project_name}-polygon-api-key"
  description             = "Polygon.io API key for stock data ingestion"
  recovery_window_in_days = 0

  tags = {
    Name = "${var.project_name}-polygon-api-key"
  }
}

resource "aws_secretsmanager_secret_version" "polygon_api_key" {
  secret_id     = aws_secretsmanager_secret.polygon_api_key.id
  secret_string = var.polygon_api_key
}
