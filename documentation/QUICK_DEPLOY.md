# 🎯 AWS Deployment - Quick Start

## TL;DR - Fastest Path to Deployment

### 1. Setup AWS Credentials (5 minutes)

```bash
# Install AWS CLI
brew install awscli

# Create IAM User in AWS Console:
# IAM → Users → Create User → terraform-deployer
# Attach policy: AdministratorAccess
# Create Access Key → Copy keys

# Configure locally
aws configure
# Paste: Access Key ID, Secret Key, Region: us-east-1
```

### 2. Enable Bedrock (2 minutes)

```bash
# In AWS Console:
# Amazon Bedrock → Model access → Request access
# Check: Anthropic Claude 3.5 Sonnet
# Submit
```

### 3. Deploy (2 minutes)

```bash
cd terraform
terraform init
terraform apply
# Type: yes
```

### 4. Test

```bash
# Copy the API URL from output, then:
curl "YOUR_API_URL?key=log_test.json"
```

**Done! 🎉**

---

## 📊 What Gets Deployed

| Resource | Purpose | Cost (Free Tier) |
|----------|---------|------------------|
| S3 Bucket | Store log files | Free |
| Lambda | Process analytics | Free (1M requests) |
| API Gateway | HTTP endpoint | Free (1M requests) |
| Bedrock | Claude AI model | ~$0.003 per 1K tokens |

**Total cost for testing: ~$0.05-0.10/month**

---

## 🆚 Credential Options Comparison

### ✅ Recommended: IAM User with Access Keys

**Pros:**
- Simple local development
- Works with all tools
- Easy to rotate

**Cons:**
- Must secure keys
- Manual setup

**When to use:** Local development, learning, POC

### AWS SSO

**Pros:**
- More secure
- Centralized management
- Temporary credentials

**Cons:**
- Requires SSO setup
- More complex

**When to use:** Enterprise, team environments

### IAM Roles (EC2/Cloud9)

**Pros:**
- No long-term credentials
- Most secure

**Cons:**
- Requires AWS compute

**When to use:** Running Terraform from AWS

---

## 📝 Pre-Deployment Checklist

Run this script to check everything:

```bash
chmod +x pre_deploy_check.sh
./pre_deploy_check.sh
```

Manual checklist:

- [ ] AWS CLI installed: `aws --version`
- [ ] AWS credentials configured: `aws sts get-caller-identity`
- [ ] Terraform installed: `terraform version`
- [ ] Bedrock enabled in AWS Console (Anthropic Claude)
- [ ] Test data exists: `log_data/log_test.json`
- [ ] In project directory: `/Users/amit/projects/bedrock-log-analyzer`

---

## 🚀 Deployment Commands

```bash
# From project root
cd terraform

# First time only
terraform init

# See what will be created
terraform plan

# Create everything
terraform apply

# Update after changes
terraform apply

# View outputs anytime
terraform output

# Delete everything
terraform destroy
```

---

## 🧪 Testing

```bash
# Get your API URL
cd terraform
terraform output api_url

# Test with cURL
curl "$(terraform output -raw api_url)?key=log_test.json"

# Test with browser
# Just open: YOUR_API_URL?key=log_test.json

# View Lambda logs
aws logs tail /aws/lambda/api_gateway_lambda --follow
```

---

## 🐛 Common Issues & Fixes

| Error | Solution |
|-------|----------|
| "Bucket already exists" | Change bucket name in `terraform/main.tf` |
| "AccessDenied" from Bedrock | Enable model access in Bedrock console |
| "Model not found" | Check model ID in `terraform/variables.tf` |
| Lambda timeout | Increase timeout in `terraform/main.tf` |
| 500 Error | Check CloudWatch logs for details |

---

## 💰 Cost Management

**Free Tier (1 year):**
- Lambda: 1M requests + 400K GB-seconds
- API Gateway: 1M requests
- S3: 5GB storage

**Bedrock costs (main expense):**
- Claude 3.5 Sonnet: $3 per 1M input tokens, $15 per 1M output
- Typical request: ~$0.01-0.02
- 100 requests/day = ~$1.50/month

**Monitoring costs:**
```bash
# Set up billing alerts in AWS Console
# Billing → Budgets → Create budget
# Alert when: Actual costs > $5
```

---

## 📚 File Structure

```
terraform/
├── main.tf           # Main infrastructure
├── variables.tf      # Configurable values
├── outputs.tf        # API URL, etc.
└── lambda_function.py # Your code
```

---

## 🔄 Update Workflow

```bash
# 1. Make code changes to lambda_function.py

# 2. Deploy updates
cd terraform
terraform apply

# 3. Test
curl "$(terraform output -raw api_url)?key=log_test.json"
```

Terraform detects changes and updates only what changed!

---

## 🎓 Next Steps After Deployment

1. ✅ Test with real data
2. ✅ Add authentication (API keys)
3. ✅ Set up monitoring/alerts
4. ✅ Configure custom domain
5. ✅ Add CI/CD pipeline

---

**🔗 Full Documentation:** [DEPLOYMENT.md](DEPLOYMENT.md)
