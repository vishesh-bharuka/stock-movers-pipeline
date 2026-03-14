# API Lambda — Packaging

data "archive_file" "api_lambda" {
  type        = "zip"
  source_file = "${path.module}/../lambdas/api/handler.py"
  output_path = "${path.module}/../lambdas/api/api.zip"
}


# API Lambda — Function

resource "aws_lambda_function" "api" {
  function_name    = "${var.project_name}-api"
  description      = "REST API — returns last 7 days of top movers from DynamoDB"
  role             = aws_iam_role.lambda_api.arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  timeout          = 10
  memory_size      = 128
  filename         = data.archive_file.api_lambda.output_path
  source_code_hash = data.archive_file.api_lambda.output_base64sha256

  environment {
    variables = {
      TABLE_NAME = aws_dynamodb_table.stock_movers.name
    }
  }

  tags = {
    Name = "${var.project_name}-api"
  }
}
