output "api_invoke_url" {
  description = "API Gateway endpoint URL - use this to call your Lambda"
  value       = "${aws_api_gateway_stage.stage.invoke_url}/"
}

output "api_url" {
  description = "Complete API URL (alias for api_invoke_url)"
  value       = "${aws_api_gateway_stage.stage.invoke_url}/"
}

output "lambda_function_name" {
  description = "Name of the deployed Lambda function"
  value       = aws_lambda_function.api_lambda.function_name
}

output "s3_bucket_name" {
  description = "S3 bucket name where log files are stored"
  value       = aws_s3_bucket.insights_bucket.bucket
}

output "example_curl_command" {
  description = "Example command to test your API"
  value       = "curl \"${aws_api_gateway_stage.stage.invoke_url}/?key=log_data/flight-XX-log.json\""
}

output "cloudwatch_log_group" {
  description = "CloudWatch log group for Lambda logs"
  value       = "/aws/lambda/${aws_lambda_function.api_lambda.function_name}"
}

output "cloudfront_domain_name" {
  description = "CloudFront distribution domain name for the React dashboard"
  value       = "https://${aws_cloudfront_distribution.frontend_distribution.domain_name}"
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID"
  value       = aws_cloudfront_distribution.frontend_distribution.id
}

output "frontend_s3_bucket" {
  description = "S3 bucket name for frontend hosting"
  value       = aws_s3_bucket.frontend_bucket.bucket
}
