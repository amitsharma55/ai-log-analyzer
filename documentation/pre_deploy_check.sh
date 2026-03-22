#!/bin/bash
# Pre-deployment checklist script
# Run this before deploying to AWS

set -e

echo "🔍 Pre-Deployment Checklist"
echo "=============================="
echo ""

# Check 1: AWS CLI installed
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI not installed"
    echo "   Install: brew install awscli"
    exit 1
else
    echo "✅ AWS CLI installed: $(aws --version)"
fi

# Check 2: AWS credentials configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured"
    echo "   Run: aws configure"
    exit 1
else
    echo "✅ AWS credentials configured"
    aws sts get-caller-identity | grep -E "UserId|Account|Arn"
fi

# Check 3: Terraform installed
if ! command -v terraform &> /dev/null; then
    echo "❌ Terraform not installed"
    echo "   Install: brew install terraform"
    exit 1
else
    echo "✅ Terraform installed: $(terraform version | head -1)"
fi

# Check 4: Log data files exist
if [ ! -f "log_data/log_test.json" ]; then
    echo "⚠️  Warning: log_data/log_test.json not found"
    echo "   This file will be uploaded to S3"
else
    echo "✅ Test data file exists: log_data/log_test.json ($(ls -lh log_data/log_test.json | awk '{print $5}'))"
fi

# Check 5: Lambda function exists
if [ ! -f "terraform/lambda_function.py" ]; then
    echo "❌ Lambda function not found: terraform/lambda_function.py"
    exit 1
else
    echo "✅ Lambda function exists"
fi

# Check 6: Check AWS region Bedrock availability
REGION=$(aws configure get region || echo "us-east-1")
echo ""
echo "📍 AWS Region: $REGION"

if [ "$REGION" != "us-east-1" ] && [ "$REGION" != "us-west-2" ] && [ "$REGION" != "ap-southeast-1" ]; then
    echo "⚠️  Warning: Bedrock may not be available in $REGION"
    echo "   Recommended regions: us-east-1, us-west-2, ap-southeast-1"
fi

# Check 7: Check Bedrock model access (optional)
echo ""
echo "🤖 Checking Bedrock access..."
if aws bedrock list-foundation-models --region $REGION &> /dev/null; then
    CLAUDE_COUNT=$(aws bedrock list-foundation-models --region $REGION 2>/dev/null | grep -i "claude" | wc -l || echo "0")
    if [ "$CLAUDE_COUNT" -gt 0 ]; then
        echo "✅ Bedrock accessible in $REGION"
    else
        echo "⚠️  Bedrock accessible but no Claude models found"
        echo "   You may need to request model access in the Bedrock console"
    fi
else
    echo "⚠️  Could not check Bedrock access (may need permissions)"
    echo "   Make sure to enable Bedrock model access in AWS Console!"
fi

# Summary
echo ""
echo "=============================="
echo "📋 Summary"
echo "=============================="
echo ""
echo "Next steps:"
echo "  1. Enable Bedrock model access in AWS Console"
echo "     → Amazon Bedrock → Model access → Anthropic Claude models"
echo ""
echo "  2. Review terraform configuration:"
echo "     → cd terraform"
echo "     → cat variables.tf"
echo ""
echo "  3. Deploy:"
echo "     → cd terraform"
echo "     → terraform init"
echo "     → terraform plan"
echo "     → terraform apply"
echo ""
echo "✨ If all checks passed, you're ready to deploy!"
