"""
Stock Movers API Lambda
------------------------
Handles GET /movers requests from API Gateway.
Retrieves the last 7 days of top mover data from DynamoDB
and returns it as clean JSON with proper HTTP status codes.
"""

import json
import os
import logging
from datetime import datetime, timedelta
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

# -------------------------------------------------------
# Logging
# -------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# -------------------------------------------------------
# AWS Clients
# -------------------------------------------------------
dynamodb = boto3.resource("dynamodb")


class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle DynamoDB Decimal types."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            # Convert to float for JSON serialization
            return float(obj)
        return super().default(obj)


def get_movers(table, days=7):
    """
    Retrieve the last N days of top mover records from DynamoDB.
    Uses Scan with a date filter since our table is small.
    """
    cutoff_date = (datetime.utcnow().date() - timedelta(days=days)).strftime("%Y-%m-%d")

    try:
        response = table.scan(
            FilterExpression="  #d >= :cutoff",
            ExpressionAttributeNames={"#d": "Date"},
            ExpressionAttributeValues={":cutoff": cutoff_date},
        )

        items = response.get("Items", [])

        # Sort by date descending (most recent first)
        items.sort(key=lambda x: x["Date"], reverse=True)

        return items

    except ClientError as e:
        logger.error(f"DynamoDB scan failed: {e}")
        raise


def build_response(status_code, body):
    """Build a standardized API Gateway response with proper headers."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
            "Cache-Control": "max-age=300",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def handler(event, context):
    """Main Lambda handler — triggered by API Gateway."""
    logger.info("=== Stock Movers API Request ===")
    logger.info(f"Event: {json.dumps(event)}")

    # Handle CORS preflight
    http_method = event.get("httpMethod", "")
    if http_method == "OPTIONS":
        return build_response(200, {"message": "CORS preflight OK"})

    # Only allow GET
    if http_method != "GET":
        return build_response(405, {
            "error": "Method Not Allowed",
            "message": f"Method {http_method} is not supported. Use GET."
        })

    # Parse optional query parameter for number of days
    query_params = event.get("queryStringParameters") or {}
    try:
        days = int(query_params.get("days", 7))
        days = min(max(days, 1), 30)  # Clamp between 1 and 30
    except (ValueError, TypeError):
        days = 7

    # Retrieve data from DynamoDB
    table_name = os.environ["TABLE_NAME"]
    table = dynamodb.Table(table_name)

    try:
        movers = get_movers(table, days=days)
    except ClientError:
        return build_response(500, {
            "error": "Internal Server Error",
            "message": "Failed to retrieve data from the database."
        })

    logger.info(f"Returning {len(movers)} records")

    return build_response(200, {
        "count": len(movers),
        "days_requested": days,
        "data": movers,
    })