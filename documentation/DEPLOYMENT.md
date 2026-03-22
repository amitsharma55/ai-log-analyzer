# 🚀 AWS Deployment Guide

Complete guide to deploy your Lambda function to AWS using Terraform.

## 📋 What Will Be Deployed

Your Terraform configuration will create:

✅ **S3 Bucket** - Stores log data files  
✅ **Lambda Function** - Processes analytics (Python 3.12, 512MB, 30s timeout)  
✅ **API Gateway** - HTTP GET endpoint to trigger Lambda  
✅ **IAM Roles & Policies** - Permissions for Lambda to access S3 and Bedrock  
✅ **Bedrock Access** - Uses Claude 3 Haiku for analysis

## 🔐 Step 1: AWS Credentials Setup

You have **3 options** for authentication:

### Option A: IAM User with Access Keys (Recommended for Local Development)

**1. Create an IAM User:**

```bash
# In AWS Console:
1. Go to IAM → Users → Create User
2. User name: terraform-deployer
3. Attach policies directly:
   - AdministratorAccess (for simplicity)
   OR for least privilege:
   - AmazonS3FullAccess
   - AWSLambda_FullAccess
   - IAMFullAccess
   - AmazonAPIGatewayAdministrator
   - AmazonBedrockFullAccess
4. Create user
```

**2. Create Access Keys:**

```bash
# In AWS Console:
1. Click on the user → Security credentials tab
2. Scroll to "Access keys" → Create access key
3. Choose "Command Line Interface (CLI)"
4. Copy the Access Key ID and Secret Access Key
```

**3. Configure AWS CLI:**

```bash
# Install AWS CLI (if not installed)
brew install awscli  # macOS
# or download from: https://aws.amazon.com/cli/

# Configure credentials
aws configure

# Enter when prompted:
AWS Access Key ID: <your-access-key-id>
AWS Secret Access Key: <your-secret-access-key>
AWS Default region name: us-east-1  # or your preferred region
Default output format: json
```

**Verify:**
```bash
aws sts get-caller-identity
```

### Option B: AWS SSO (Better for Organizations)

```bash
aws configure sso
# Follow the prompts
```

### Option C: Environment Variables

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"
```

## 🎯 Step 2: Enable Bedrock Model Access

**CRITICAL:** You must request access to Claude models in Bedrock!

```bash
# In AWS Console:
1. Navigate to Amazon Bedrock
2. Go to "Model access" in the left sidebar
3. Click "Manage model access"
4. Find "Anthropic" and check:
   ✅ Claude 3 Haiku
   ✅ Claude 3.5 Sonnet (optional, better quality)
5. Click "Request model access"
6. Wait 2-5 minutes for approval (usually instant)
```

**Verify model access:**
```bash
aws bedrock list-foundation-models --region us-east-1 | grep -i claude
```

## 📦 Step 3: Prepare Your Data Files

Your Terraform config uploads files from `log_data/` to S3:

```bash
# Make sure you have test data ready
ls -lh log_data/

# Should show:
# log_test.json (40 KB)

# Optional: Add the optimized file
cp archive/log_minimal.json log_data/
```

## 🔧 Step 4: Review & Customize Terraform Config

**Check variables:**

```bash
cd terraform

# View current settings
cat variables.tf
```

**Customize if needed** - Create `terraform.tfvars`:

```bash
# Create terraform.tfvars
cat > terraform.tfvars << 'EOF'
region            = "us-east-1"
stage             = "prod"
bedrock_model_id  = "anthropic.claude-3-5-sonnet-20241022-v2:0"  # or use haiku for cheaper
max_tokens        = 1500
temperature       = 0.1
top_p             = 0.9
EOF
```

**Model Options:**

| Model | ID | Speed | Cost | Best For |
|-------|-----|-------|------|----------|
| Claude 3 Haiku | `anthropic.claude-3-haiku-20240307-v1:0` | Fastest | Cheapest | Development/Testing |
| Claude 3.5 Sonnet | `anthropic.claude-3-5-sonnet-20241022-v2:0` | Medium | Medium | Production (recommended) |
| Claude 3 Opus | `anthropic.claude-3-opus-20240229-v1:0` | Slowest | Expensive | Maximum quality |

## 🚀 Step 5: Deploy with Terraform

```bash
cd terraform

# 1. Initialize Terraform
terraform init

# 2. Preview changes
terraform plan

# 3. Deploy!
terraform apply

# Review the plan, then type: yes
```

**What to expect:**
- Takes 1-2 minutes
- Creates ~10 resources
- Outputs the API Gateway URL at the end

## ✅ Step 6: Test Your Deployment

**Save the API URL from terraform output:**

```bash
# If you missed it:
terraform output api_url
```

**Test with cURL:**

```bash
# Using your API URL
API_URL=$(terraform output -raw api_url)

# Test with a single file
curl "${API_URL}?key=log_test.json"

# Or with full log
curl "${API_URL}?key=log_minimal.json"
```

**Expected Response:**
```json
{
  "bucket": "log-analyzer-insights-bucket",
  "keys": ["log_test.json"],
  "model_id": "anthropic.claude-3-5-sonnet-20241022-v2:0",
  "insights": {
    "dashboard_summary": { ... },
    ...
  }
}
```

## 📊 Step 7: Monitor & Debug

**View Lambda Logs:**

```bash
# In AWS Console:
CloudWatch → Log Groups → /aws/lambda/api_gateway_lambda

# Or via CLI:
aws logs tail /aws/lambda/api_gateway_lambda --follow
```

**Check S3 Contents:**

```bash
aws s3 ls s3://log-analyzer-insights-bucket/
```

**Test Lambda Directly:**

```bash
aws lambda invoke \
  --function-name api_gateway_lambda \
  --payload '{"queryStringParameters":{"key":"log_test.json"}}' \
  response.json

cat response.json | jq .
```

## 💰 Cost Estimate

For testing/development (100 requests/day):

| Service | Cost/Month |
|---------|-----------|
| Lambda (100 requests @ 30s) | ~$0.00 (free tier) |
| API Gateway (100 requests) | ~$0.00 (free tier) |
| S3 Storage (1 MB) | ~$0.00 |
| Bedrock Claude Haiku (100 calls) | ~$0.05 |
| **Total** | **~$0.05/month** |

For production (1000 requests/day with Sonnet):
- ~$15-20/month

## 🧹 Step 8: Cleanup (When Done)

**Destroy all resources:**

```bash
cd terraform
terraform destroy

# Type: yes
```

This removes everything and stops all charges.

## 🐛 Troubleshooting

### "Error: S3 bucket already exists"

If the bucket name is taken, edit `terraform/main.tf`:

```terraform
resource "aws_s3_bucket" "insights_bucket" {
  bucket = "log-analyzer-insights-bucket-YOUR-UNIQUE-ID"
}
```

### "AccessDeniedException" from Bedrock

- Make sure you've enabled model access in Bedrock console
- Check your region matches (us-east-1)
- Verify IAM permissions include `bedrock:InvokeModel`

### "No such file or directory: log_data/"

```bash
# Make sure you're in the project root
cd /Users/amit/projects/bedrock-log-analyzer

# Then run terraform from there
cd terraform
terraform apply
```

### Lambda Timeout Errors

If processing large files:

```terraform
# In main.tf, increase timeout:
resource "aws_lambda_function" "api_lambda" {
  ...
  timeout     = 60  # Increase from 30 to 60 seconds
  memory_size = 1024  # More memory = faster processing
}
```

### API Returns 500 Error

Check CloudWatch logs:
```bash
aws logs tail /aws/lambda/api_gateway_lambda --follow
```

Common issues:
- File not found in S3
- Bedrock permissions
- Model ID typo

## 📚 Next Steps

1. **Add Custom Domain** (Optional):
   - Register domain in Route 53
   - Create ACM certificate
   - Configure API Gateway custom domain

2. **Add Authentication**:
   - API Gateway API keys
   - AWS Cognito
   - IAM authorization

3. **CI/CD Pipeline**:
   - GitHub Actions for auto-deployment
   - Terraform Cloud for state management

4. **Monitoring**:
   - CloudWatch Alarms
   - X-Ray tracing
   - Cost alerts

## 🎯 Quick Reference

```bash
# Deploy
cd terraform
terraform init
terraform apply

# Update after code changes
terraform apply

# View outputs
terraform output

# Destroy everything
terraform destroy

# Test API
curl "$(terraform output -raw api_url)?key=log_test.json"
```

## 🔒 Security Best Practices

1. ✅ **Never commit AWS credentials** - Use `.gitignore`
2. ✅ **Use least privilege IAM** - Don't use admin for production
3. ✅ **Enable S3 encryption** - Already configured
4. ✅ **Block public S3 access** - Already configured
5. ✅ **Rotate access keys** - Every 90 days
6. ✅ **Use AWS Secrets Manager** - For API keys in production
7. ✅ **Enable CloudTrail** - Audit all API calls

---

**Ready to deploy?** Start with Step 1! 🚀
