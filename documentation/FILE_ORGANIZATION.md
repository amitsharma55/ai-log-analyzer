# File Organization & Workflow

## 📁 Project Structure

```
├── terraform/                  # AWS Lambda deployment
│   ├── lambda_function.py      # Main Lambda (supports Bedrock + OpenAI/Ollama)
│   ├── main.tf                 # Terraform config
│   └── ...
│
├── archive/                    # Large source files (rarely modified)
│   ├── log1.json              # ✅ Original data (13 MB)
│   ├── log2.json              # ✅ Original data (6.7 MB)
│   └── log_minimal.json       # 🔄 Optimized (395 KB, 1000 passengers)
│
├── log_data/                   # Active test data
│   └── log_test.json          # 🔄 Test sample (40 KB, 100 passengers)
│
├── local_test.py              # ✅ Main test runner (script)
├── local_api.py               # ✅ HTTP API server (endpoint)
├── api_tester.html            # ✅ Web UI for API testing
├── create_minimal_log.py      # ✅ Optimize original logs
├── create_test_sample.py      # ✅ Create test samples
│
├── .env                       # ✅ Your local config (gitignored)
├── .env.example               # ✅ Template for others
└── requirements.txt           # ✅ Dependencies
```

## 🔄 Workflow

### One-Time Setup
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 3. Create optimized log files
python3 create_minimal_log.py        # Creates archive/log_minimal.json
python3 create_test_sample.py 100    # Creates log_data/log_test.json
```

### Daily Testing

**Option 1: Quick Script Test**
```bash
# Just run the test!
python local_test.py

# Results saved to: test_output.json
```

**Option 2: API Server (HTTP Endpoint)**
```bash
# Start server
python local_api.py

# In browser, open: api_tester.html
# Or use curl:
curl "http://localhost:8000/?key=log_data/log_test.json"
```

### Regenerate Test Files
```bash
# If you update archive files or want different settings:
python3 create_minimal_log.py              # Optimize all 1000 passengers
python3 create_test_sample.py 100          # Create 100-passenger sample
python3 create_test_sample.py 50           # Or 50 for faster tests
```

## 🗂️ File Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Keep in git (source code/config) |
| 🔄 | Generated (gitignored, can recreate) |
| ⚙️ | Configuration (gitignored if contains secrets) |

## 🧹 Cleanup

Run the cleanup script to remove redundant files:
```bash
chmod +x cleanup.sh
./cleanup.sh
```

## 📊 File Sizes

| File | Size | Purpose |
|------|------|---------|
| `archive/log1.json` | 13 MB | Original data (all fields) |
| `archive/log_minimal.json` | 395 KB | Optimized (essential fields only) |
| `log_data/log_test.json` | 40 KB | Test sample (100 passengers) |

## 🎯 Which File to Use When

| Scenario | File | Why |
|----------|------|-----|
| Local testing | `log_data/log_test.json` | Small, fast, fits in token limits |
| Production testing | `archive/log_minimal.json` | All passengers, all essential data |
| AWS Bedrock deployment | `archive/log1.json` or `log_minimal.json` | Higher limits, can handle larger files |
| Quick validation | Create smaller sample (25-50 passengers) | Fastest iteration |

## 🚀 Deployment

When ready to deploy to AWS:
```bash
cd terraform
terraform init
terraform plan
terraform apply
```

The same `lambda_function.py` works in both local and production modes!
