# Input Variables

variable "aws_region" {
  description = "AWS region for all resources"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "stock-movers"
}

variable "polygon_api_key" {
  description = "Polygon.io API key for stock data"
  type        = string
  sensitive   = true
}
