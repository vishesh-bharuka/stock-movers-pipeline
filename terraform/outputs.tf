# Outputs

output "api_url" {
  description = "Full URL for the GET /movers endpoint"
  value       = "${aws_api_gateway_stage.prod.invoke_url}/movers"
}

output "api_base_url" {
  description = "API Gateway stage invoke URL"
  value       = aws_api_gateway_stage.prod.invoke_url
}

output "dynamodb_table_name" {
  description = "Name of the DynamoDB table"
  value       = aws_dynamodb_table.stock_movers.name
}

output "ingestion_lambda_name" {
  description = "Name of the ingestion Lambda function"
  value       = aws_lambda_function.ingestion.function_name
}

output "frontend_url" {
  description = "URL of the frontend website"
  value       = "http://${aws_s3_bucket.frontend.id}.s3-website-${var.aws_region}.amazonaws.com"
}

output "s3_bucket_name" {
  description = "Name of the S3 frontend bucket"
  value       = aws_s3_bucket.frontend.id
}