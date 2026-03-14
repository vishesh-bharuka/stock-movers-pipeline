"""
Stock Movers Ingestion Lambda
-------------------------------
Triggered daily by EventBridge. Fetches stock data from Polygon.io
for each ticker in the watchlist, calculates the percentage change,
identifies the top mover, and stores the result in DynamoDB.
"""

import json
import os
import logging
import time
from datetime import datetime, timedelta
from decimal import Decimal
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

import boto3
from botocore.exceptions import ClientError

# -------------------------------------------------------
# Configuration
# -------------------------------------------------------
WATCHLIST = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA", "NVDA"]
MAX_RETRIES = 3
RETRY_DELAY_SECONDS = 2

# -------------------------------------------------------
# Logging
# -------------------------------------------------------
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# -------------------------------------------------------
# AWS Clients
# -------------------------------------------------------
dynamodb = boto3.resource("dynamodb")
secrets_client = boto3.client("secretsmanager")


def get_api_key():
    """Retrieve the Polygon API key from AWS Secrets Manager."""
    secret_name = os.environ["SECRET_NAME"]
    try:
        response = secrets_client.get_secret_value(SecretId=secret_name)
        return response["SecretString"]
    except ClientError as e:
        logger.error(f"Failed to retrieve secret '{secret_name}': {e}")
        raise


def fetch_stock_data(ticker, api_key, date_str):
    """
    Fetch daily open/close data for a single ticker from Polygon.io.
    Implements retry logic for transient failures and rate limits.
    """
    url = (
        f"https://api.polygon.io/v1/open-close/{ticker}/{date_str}"
        f"?adjusted=true&apiKey={api_key}"
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            logger.info(f"Fetching {ticker} (attempt {attempt}/{MAX_RETRIES})")
            req = Request(url, headers={"User-Agent": "stock-movers-pipeline/1.0"})
            with urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())

            if data.get("status") == "NOT_FOUND":
                logger.warning(f"No data found for {ticker} on {date_str}")
                return None

            return data

        except HTTPError as e:
            if e.code == 429:
                wait_time = RETRY_DELAY_SECONDS * attempt
                logger.warning(f"Rate limited on {ticker}. Waiting {wait_time}s...")
                time.sleep(wait_time)
            elif e.code == 404:
                logger.warning(f"No data for {ticker} on {date_str} (404)")
                return None
            else:
                logger.error(f"HTTP error fetching {ticker}: {e.code} {e.reason}")
                if attempt == MAX_RETRIES:
                    raise
                time.sleep(RETRY_DELAY_SECONDS)

        except URLError as e:
            logger.error(f"Network error fetching {ticker}: {e.reason}")
            if attempt == MAX_RETRIES:
                raise
            time.sleep(RETRY_DELAY_SECONDS)

    return None


def calculate_percent_change(open_price, close_price):
    """Calculate percentage change: ((Close - Open) / Open) * 100"""
    if open_price == 0:
        return 0.0
    return round(((close_price - open_price) / open_price) * 100, 4)


def get_most_recent_trading_day():
    """
    Determine the most recent trading day.
    If today is a weekend, step back to Friday.
    """
    today = datetime.utcnow().date()

    # If it's Monday before market close, use last Friday
    # If it's weekend, use last Friday
    if today.weekday() == 5:  # Saturday
        today -= timedelta(days=1)
    elif today.weekday() == 6:  # Sunday
        today -= timedelta(days=2)
    elif today.weekday() == 0:  # Monday — market data may not be ready yet
        today -= timedelta(days=3)

    return today.strftime("%Y-%m-%d")


def handler(event, context):
    """Main Lambda handler — triggered by EventBridge."""
    logger.info("=== Stock Movers Ingestion Started ===")
    logger.info(f"Event: {json.dumps(event)}")

    # Retrieve API key from Secrets Manager
    api_key = get_api_key()

    # Determine the trading day to analyze
    trading_date = get_most_recent_trading_day()
    logger.info(f"Analyzing trading day: {trading_date}")

    # Fetch data for each ticker and calculate % change
    results = []
    for ticker in WATCHLIST:
        data = fetch_stock_data(ticker, api_key, trading_date)
        if data is None:
            logger.warning(f"Skipping {ticker} — no data available")
            continue

        open_price = data.get("open", 0)
        close_price = data.get("close", 0)
        pct_change = calculate_percent_change(open_price, close_price)

        results.append({
            "ticker": ticker,
            "open_price": open_price,
            "close_price": close_price,
            "percent_change": pct_change,
            "abs_percent_change": abs(pct_change),
        })

        logger.info(f"{ticker}: Open={open_price}, Close={close_price}, Change={pct_change}%")

        # Small delay to respect free-tier rate limits (5 calls/min)
        time.sleep(13)

    if not results:
        logger.error("No stock data retrieved for any ticker. Aborting.")
        return {
            "statusCode": 500,
            "body": json.dumps({"error": "No stock data available"})
        }

    # Find the top mover (highest absolute % change)
    top_mover = max(results, key=lambda x: x["abs_percent_change"])
    logger.info(f"Top mover: {top_mover['ticker']} with {top_mover['percent_change']}% change")

    # Write to DynamoDB
    table_name = os.environ["TABLE_NAME"]
    table = dynamodb.Table(table_name)

    item = {
        "Date": trading_date,
        "Ticker": top_mover["ticker"],
        "PercentChange": Decimal(str(top_mover["percent_change"])),
        "ClosePrice": Decimal(str(top_mover["close_price"])),
    }

    try:
        table.put_item(Item=item)
        logger.info(f"Successfully stored result in DynamoDB: {item}")
    except ClientError as e:
        logger.error(f"Failed to write to DynamoDB: {e}")
        raise

    logger.info("=== Stock Movers Ingestion Complete ===")

    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": "Top mover recorded successfully",
            "date": trading_date,
            "ticker": top_mover["ticker"],
            "percent_change": top_mover["percent_change"],
            "close_price": top_mover["close_price"],
        })
    }