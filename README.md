# Stock Movers Pipeline

A fully automated, serverless data pipeline that tracks which tech stock from a curated watchlist moved the most each day. Built entirely on AWS Free Tier with Infrastructure as Code.

**Live Dashboard:** [http://stock-movers-frontend-080147880703.s3-website-us-east-1.amazonaws.com](http://stock-movers-frontend-080147880703.s3-website-us-east-1.amazonaws.com)

**API Endpoint:** `GET https://1ov5qc1cv3.execute-api.us-east-1.amazonaws.com/prod/movers`

---

## Architecture
```
EventBridge (daily cron) → Ingestion Lambda → Polygon.io API → DynamoDB
                                                                    ↓
S3 Static Website ← API Gateway ← API Lambda ← ← ← ← ← ← ← ← ← ┘
```

### Components

- **EventBridge** — Cron rule triggers the ingestion Lambda at 9 PM UTC (Mon–Fri), after US market close.
- **Ingestion Lambda** (Python 3.12) — Fetches daily open/close data for each ticker from Polygon.io, calculates `((Close - Open) / Open) × 100`, identifies the top mover by absolute % change, and writes the result to DynamoDB.
- **DynamoDB** — Stores one record per day: Date, Ticker, PercentChange, ClosePrice.
- **API Lambda** (Python 3.12) — Handles `GET /movers`, reads the last 7 days from DynamoDB, returns clean JSON with proper HTTP status codes and caching headers.
- **API Gateway** — REST API with CORS support, fronting the API Lambda.
- **S3** — Hosts the static frontend (HTML/CSS/JS) with public website hosting enabled.
- **Secrets Manager** — Stores the Polygon.io API key securely (never in code or environment variables).
- **CloudWatch** — Log groups with 14-day retention and error alarms for both Lambdas.

### Watchlist

`AAPL` · `MSFT` · `GOOGL` · `AMZN` · `TSLA` · `NVDA`

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| IaC | Terraform (~5.0) |
| Backend | Python 3.12, AWS Lambda |
| Data | Polygon.io (free tier) |
| Database | DynamoDB (PAY_PER_REQUEST) |
| API | API Gateway (REST) |
| Frontend | Vanilla HTML/CSS/JS, Chart.js |
| Hosting | S3 Static Website |
| CI/CD | GitHub Actions |
| Monitoring | CloudWatch Logs & Alarms |
| Secrets | AWS Secrets Manager |

---

## Repository Structure
```
stock-movers-pipeline/
├── terraform/                  # Infrastructure as Code
│   ├── providers.tf            # AWS provider config
│   ├── variables.tf            # Input variables
│   ├── outputs.tf              # Stack outputs
│   ├── dynamodb.tf             # DynamoDB table
│   ├── iam.tf                  # IAM roles (least-privilege)
│   ├── secrets.tf              # Secrets Manager
│   ├── lambda_ingestion.tf     # Ingestion Lambda + EventBridge
│   ├── lambda_api.tf           # API Lambda
│   ├── api_gateway.tf          # REST API Gateway + CORS
│   ├── s3_frontend.tf          # S3 static website hosting
│   └── cloudwatch.tf           # Log groups + alarms
├── lambdas/
│   ├── ingestion/
│   │   └── handler.py          # Daily stock data ingestion
│   └── api/
│       └── handler.py          # GET /movers API handler
├── frontend/
│   ├── index.html              # Dashboard markup
│   ├── style.css               # Responsive styles
│   └── app.js                  # Data fetching + Chart.js
├── .github/workflows/
│   └── deploy.yml              # CI/CD pipeline
├── .gitignore
└── README.md
```

---

## Deployment Guide

### Prerequisites

- [Terraform](https://developer.hashicorp.com/terraform/install) >= 1.5
- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured with credentials
- A free [Polygon.io](https://polygon.io/) API key

### Steps

1. **Clone the repository**
```bash
   git clone https://github.com/vishesh-bharuka/stock-movers-pipeline.git
   cd stock-movers-pipeline
```

2. **Configure variables**
```bash
   cd terraform
   cp terraform.tfvars.example terraform.tfvars
```

   Edit `terraform.tfvars` and add your Polygon API key.

3. **Deploy infrastructure**
```bash
   terraform init
   terraform plan
   terraform apply
```

4. **Verify deployment**
```bash
   # Test the API
   curl $(terraform output -raw api_url)

   # Open the frontend
   open $(terraform output -raw frontend_url)
```

5. **Trigger ingestion manually (optional)**
```bash
   aws lambda invoke \
     --function-name stock-movers-ingestion \
     --payload '{}' \
     --cli-binary-format raw-in-base64-out \
     --cli-read-timeout 120 \
     response.json
```

### CI/CD

The GitHub Actions workflow (`.github/workflows/deploy.yml`) runs on every push to `main`. It requires three repository secrets:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `POLYGON_API_KEY`

> **Note:** The current setup uses local Terraform state. For a production deployment, a remote backend (e.g., S3 + DynamoDB locking) would enable the CI/CD pipeline to manage state across runs.

---

## API Reference

### `GET /movers`

Returns the last 7 days of top movers.

**Query Parameters:**

| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `days` | int | 7 | Number of days to retrieve (1–30) |

**Response:**
```json
{
  "count": 7,
  "days_requested": 7,
  "data": [
    {
      "Date": "2026-03-13",
      "Ticker": "NVDA",
      "PercentChange": -2.5254,
      "ClosePrice": 180.25
    }
  ]
}
```

**Status Codes:**

| Code | Meaning |
|------|---------|
| 200 | Success |
| 405 | Method not allowed |
| 500 | Internal server error |

---

## Security

- **No secrets in code** — API key stored in AWS Secrets Manager, not environment variables or source code.
- **Least-privilege IAM** — Ingestion Lambda can only `PutItem`; API Lambda can only `Scan`/`Query`. Neither has broader permissions.
- **`.gitignore`** — Terraform state, `.env`, and `terraform.tfvars` are excluded from version control.
- **CORS** — API Gateway configured to allow cross-origin requests from the S3 frontend only.

---

## Trade-offs & Challenges

- **Terraform state is local** — For a team environment, state should be stored remotely in S3 with DynamoDB locking. This was kept local for simplicity in a single-developer context.
- **Root AWS account** — Used for speed during the challenge. In production, a dedicated IAM user with scoped permissions would be used.
- **Polygon.io free tier rate limits** — The ingestion Lambda includes a 13-second delay between API calls (5 calls/minute limit), which extends execution time to ~80 seconds. A paid tier would allow parallel requests.
- **Seed data** — Historical records were manually inserted to demonstrate the 7-day view since the pipeline was deployed mid-week.
- **S3 website hosting** — Uses HTTP, not HTTPS. For production, CloudFront would be added as a CDN with an SSL certificate.

---

## Cleanup

To tear down all resources and avoid any charges:
```bash
cd terraform
terraform destroy
```

Type `yes` when prompted.