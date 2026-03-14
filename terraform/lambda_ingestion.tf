# Ingestion Lambda — Packaging

data "archive_file" "ingestion_lambda" {
  type        = "zip"
  source_file = "${path.module}/../lambdas/ingestion/handler.py"
  output_path = "${path.module}/../lambdas/ingestion/ingestion.zip"
}



# Ingestion Lambda — Function

resource "aws_lambda_function" "ingestion" {
  function_name    = "${var.project_name}-ingestion"
  description      = "Daily stock data ingestion — fetches top mover from Polygon.io"
  role             = aws_iam_role.lambda_ingestion.arn
  handler          = "handler.handler"
  runtime          = "python3.12"
  timeout          = 120
  memory_size      = 128
  filename         = data.archive_file.ingestion_lambda.output_path
  source_code_hash = data.archive_file.ingestion_lambda.output_base64sha256

  environment {
    variables = {
      TABLE_NAME  = aws_dynamodb_table.stock_movers.name
      SECRET_NAME = aws_secretsmanager_secret.polygon_api_key.name
    }
  }

  tags = {
    Name = "${var.project_name}-ingestion"
  }
}


# EventBridge — Daily Cron Schedule

resource "aws_cloudwatch_event_rule" "daily_ingestion" {
  name                = "${var.project_name}-daily-ingestion"
  description         = "Triggers stock ingestion Lambda once daily at 9PM UTC (after US market close)"
  schedule_expression = "cron(0 21 ? * MON-FRI *)"

  tags = {
    Name = "${var.project_name}-daily-ingestion"
  }
}

resource "aws_cloudwatch_event_target" "ingestion_target" {
  rule      = aws_cloudwatch_event_rule.daily_ingestion.name
  target_id = "ingestion-lambda"
  arn       = aws_lambda_function.ingestion.arn
}

resource "aws_lambda_permission" "eventbridge_invoke" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.ingestion.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.daily_ingestion.arn
}