# ========================================
# S3 Bucket for React Dashboard Hosting
# ========================================

resource "aws_s3_bucket" "frontend_bucket" {
  bucket = var.frontend_bucket_name

  tags = {
    Name        = "GAM Dashboard Frontend"
    Environment = var.stage
  }
}

# Enable versioning for the frontend bucket
resource "aws_s3_bucket_versioning" "frontend_versioning" {
  bucket = aws_s3_bucket.frontend_bucket.id

  versioning_configuration {
    status = "Enabled"
  }
}

# S3 bucket website configuration
resource "aws_s3_bucket_website_configuration" "frontend_website" {
  bucket = aws_s3_bucket.frontend_bucket.id

  index_document {
    suffix = "index.html"
  }

  error_document {
    key = "index.html" # For SPA routing
  }
}

# Block public access at bucket level (CloudFront will access via OAC)
resource "aws_s3_bucket_public_access_block" "frontend_public_access_block" {
  bucket = aws_s3_bucket.frontend_bucket.id

  block_public_acls       = true
  block_public_policy     = false # Allow bucket policy for CloudFront
  ignore_public_acls      = true
  restrict_public_buckets = false
}

# CORS configuration for API calls
resource "aws_s3_bucket_cors_configuration" "frontend_cors" {
  bucket = aws_s3_bucket.frontend_bucket.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "HEAD"]
    allowed_origins = ["*"]
    expose_headers  = ["ETag"]
    max_age_seconds = 3000
  }
}

# ========================================
# CloudFront Origin Access Control (OAC)
# ========================================

resource "aws_cloudfront_origin_access_control" "frontend_oac" {
  name                              = "${var.frontend_bucket_name}-oac"
  description                       = "OAC for GAM Dashboard"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

# ========================================
# CloudFront Distribution
# ========================================

resource "aws_cloudfront_distribution" "frontend_distribution" {
  enabled             = true
  is_ipv6_enabled     = true
  default_root_object = "index.html"
  price_class         = "PriceClass_100" # Use only North America and Europe edge locations for cost savings

  origin {
    domain_name              = aws_s3_bucket.frontend_bucket.bucket_regional_domain_name
    origin_id                = "S3-${var.frontend_bucket_name}"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend_oac.id
  }

  default_cache_behavior {
    allowed_methods        = ["GET", "HEAD", "OPTIONS"]
    cached_methods         = ["GET", "HEAD"]
    target_origin_id       = "S3-${var.frontend_bucket_name}"
    viewer_protocol_policy = "redirect-to-https"
    compress               = true

    forwarded_values {
      query_string = false
      cookies {
        forward = "none"
      }
    }

    min_ttl     = 0
    default_ttl = 3600   # 1 hour
    max_ttl     = 86400  # 24 hours
  }

  # Custom error response for SPA routing
  custom_error_response {
    error_code         = 403
    response_code      = 200
    response_page_path = "/index.html"
  }

  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
  }

  tags = {
    Name        = "GAM Dashboard CDN"
    Environment = var.stage
  }
}

# ========================================
# S3 Bucket Policy for CloudFront OAC
# ========================================

resource "aws_s3_bucket_policy" "frontend_bucket_policy" {
  bucket = aws_s3_bucket.frontend_bucket.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowCloudFrontOAC"
        Effect = "Allow"
        Principal = {
          Service = "cloudfront.amazonaws.com"
        }
        Action   = "s3:GetObject"
        Resource = "${aws_s3_bucket.frontend_bucket.arn}/*"
        Condition = {
          StringEquals = {
            "AWS:SourceArn" = aws_cloudfront_distribution.frontend_distribution.arn
          }
        }
      }
    ]
  })

  depends_on = [aws_s3_bucket_public_access_block.frontend_public_access_block]
}

# ========================================
# Build React App (Local Execution)
# ========================================

resource "null_resource" "build_frontend" {
  triggers = {
    # Rebuild when package.json or any source file changes
    package_json = filemd5("${path.module}/../gam-dashboard/package.json")
    always_run   = timestamp() # Force rebuild on every apply (remove this if you want conditional builds)
  }

  provisioner "local-exec" {
    working_dir = "${path.module}/../gam-dashboard"
    command     = "npm install && npm run build"
  }
}

# ========================================
# Upload Built Files to S3
# ========================================

resource "null_resource" "upload_frontend" {
  depends_on = [
    null_resource.build_frontend,
    aws_s3_bucket.frontend_bucket,
    aws_s3_bucket_policy.frontend_bucket_policy
  ]

  triggers = {
    # Re-upload when build completes
    build_id = null_resource.build_frontend.id
  }

  provisioner "local-exec" {
    command = <<-EOT
      aws s3 sync ${path.module}/../gam-dashboard/dist/ s3://${var.frontend_bucket_name}/ \
        --delete \
        --cache-control "public, max-age=31536000" \
        --exclude "index.html" \
        --exclude "data.json"
      
      # Upload index.html with no-cache to ensure latest version
      aws s3 cp ${path.module}/../gam-dashboard/dist/index.html s3://${var.frontend_bucket_name}/index.html \
        --cache-control "no-cache, no-store, must-revalidate"
      
      # Upload data.json with no-cache
      aws s3 cp ${path.module}/../gam-dashboard/public/data.json s3://${var.frontend_bucket_name}/data.json \
        --cache-control "no-cache, no-store, must-revalidate"
    EOT
  }
}

# ========================================
# Invalidate CloudFront Cache After Upload
# ========================================

resource "null_resource" "invalidate_cloudfront" {
  depends_on = [null_resource.upload_frontend]

  triggers = {
    upload_id = null_resource.upload_frontend.id
  }

  provisioner "local-exec" {
    command = "aws cloudfront create-invalidation --distribution-id ${aws_cloudfront_distribution.frontend_distribution.id} --paths '/*'"
  }
}
