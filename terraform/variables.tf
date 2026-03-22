variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "stage" {
  description = "API Gateway stage name"
  type        = string
  default     = "prod"
}

variable "frontend_bucket_name" {
  description = "S3 bucket name for hosting React dashboard"
  type        = string
  default     = "log-analyzer-gam-dashboard"
}
//variable "bucket_name" {
//  description = "S3 bucket that holds the data files"
//  type        = string
//}

variable "bedrock_model_id" {
  description = "Bedrock model id (recommended: us.anthropic.claude-3-5-sonnet-20241022-v2:0)"
  type        = string
  default     = "us.anthropic.claude-3-5-sonnet-20241022-v2:0"
}

variable "max_tokens" {
  description = "Max tokens to generate"
  type        = number
  default     = 1500
}

variable "temperature" {
  description = "Model temperature"
  type        = number
  default     = 0.3
}

variable "top_p" {
  description = "Model topP"
  type        = number
  default     = 0.9
}
