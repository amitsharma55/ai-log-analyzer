# 🚀 Bedrock Log Analyzer

An AI-powered analytics platform that analyzes in-flight WiFi advertising logs using **AWS Bedrock (Claude)** to generate actionable insights — click-through rates, persona-based targeting, ad suppression candidates, and more.

Comes with a **React dashboard** for visualization and full **Terraform IaC** for one-command AWS deployment.

---

## 📋 What It Does

Feed it passenger ad interaction logs → get structured AI-generated insights:

- **Dashboard Summary** — total users, ad-eligible audience, CTR, skip rates
- **Ad Performance** — most/least clicked creatives, click share analysis
- **Persona Insights** — targeting recommendations per traveler segment
- **Suppression Candidates** — high-skip ads to remove
- **Compliance Metrics** — opt-out and consent tracking

---

## 🏗️ Architecture

```
React Dashboard → API Gateway → Lambda → AWS Bedrock (Claude 3.5)
                                  ↕
                              S3 (Log Storage)
```

| Component | Technology |
|-----------|-----------|
| Frontend | React + Vite + Tailwind |
| CDN | AWS CloudFront |
| API | AWS API Gateway |
| Compute | AWS Lambda (Python 3.12) |
| AI | AWS Bedrock (Claude 3.5 Sonnet v2) |
| Storage | Amazon S3 |
| IaC | Terraform |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+ & npm
- AWS CLI configured (for deployment)
- Terraform >= 1.0 (for deployment)

### 1. Clone & Install

```bash
git clone https://github.com/your-username/bedrock-log-analyzer.git
cd bedrock-log-analyzer

# Python dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Dashboard dependencies
cd gam-dashboard
npm install
cd ..
```

### 2. Configure Environment

```bash
cp documentation/env.example .env
```

Edit `.env` with your preferred LLM provider:

**Option A: Ollama (free, local, no API key needed)**
```env
LOCAL_MODE=true
USE_OLLAMA=true
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=qwen2.5:7b
```

**Option B: OpenAI**
```env
LOCAL_MODE=true
USE_OLLAMA=false
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-4o-mini
```

### 3. Run Locally

**Quick test (CLI):**
```bash
cd documentation
python local_test.py
```

**Local API server:**
```bash
cd documentation
python local_api.py
# → http://localhost:8000/?key=log_data/flight-XX-log.json
```

**Dashboard dev server:**
```bash
cd gam-dashboard
npm run dev
# → http://localhost:5173
```

---

## ☁️ Deploy to AWS

The `terraform/` directory contains full infrastructure-as-code to deploy everything to AWS.

```bash
cd terraform
terraform init
terraform plan     # review what will be created
terraform apply    # deploy (type 'yes')
```

This creates: S3 buckets, Lambda function, API Gateway, CloudFront CDN — all wired together.

See [documentation/DEPLOYMENT.md](documentation/DEPLOYMENT.md) and [documentation/QUICK_DEPLOY.md](documentation/QUICK_DEPLOY.md) for detailed steps.

### Bedrock Model Settings

Edit `terraform/variables.tf` to customize:

```hcl
variable "bedrock_model_id" {
  default = "us.anthropic.claude-3-5-sonnet-20241022-v2:0"
}

variable "max_tokens" {
  default = 1500
}

variable "temperature" {
  default = 0.3
}
```

---

## 📁 Project Structure

```
bedrock-log-analyzer/
├── gam-dashboard/            # React + Vite frontend
│   ├── src/App.jsx           # Main dashboard component
│   └── public/data.json      # Fallback/demo data
├── terraform/                # AWS infrastructure
│   ├── main.tf               # Lambda, API Gateway, S3
│   ├── frontend.tf           # CloudFront + S3 hosting
│   ├── lambda_function.py    # Core analysis logic
│   └── variables.tf          # Configurable settings
├── log_data/                 # Sample flight log files
├── documentation/            # Guides & local testing tools
│   ├── local_test.py         # CLI test runner
│   ├── local_api.py          # Local HTTP server
│   ├── env.example           # Environment template
│   └── api_tester.html       # Browser-based API tester
└── requirements.txt          # Python dependencies
```

---

## 📊 Sample Input / Output

**Input:** Passenger ad interaction log
```json
{
  "passengers": [{
    "pax_id": "PAX12345",
    "persona": "Corporate_Road_Warrior",
    "ad_events": {
      "impressions": 15,
      "clicks": ["ExpenseApp_Pro", "ManagedVPN_Suite"],
      "skips": ["Generic_Car_Insurance"]
    }
  }]
}
```

**Output:** AI-generated insights
```json
{
  "dashboard_summary": {
    "users_total": 100,
    "users_ads_eligible": 86,
    "ctr": 0.0747,
    "skip_rate": 0.05
  },
  "persona_top_clicked_ads": [{
    "persona": "Corporate_Road_Warrior",
    "users": 35,
    "top_clicked_ads": [{"creative_id": "ExpenseApp_Pro", "clicks": 13}]
  }],
  "skip_based_suppression_candidates": [
    {"creative_id": "Generic_Car_Insurance", "skips": 15}
  ]
}
```

---

## 📄 License

MIT

---

**Built with ❤️ by Amit**
