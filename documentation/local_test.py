#!/usr/bin/env python3
"""
Local test script for Lambda function.
This script simulates API Gateway events and tests the Lambda function locally.
"""

import json
import os
import sys
from pathlib import Path

# Load .env file if it exists (optional dependency)
try:
    from dotenv import load_dotenv
    load_dotenv()  # Loads variables from .env file into os.environ
    print("✓ Loaded configuration from .env file")
except ImportError:
    print("ℹ️  python-dotenv not installed. Using system environment variables.")
    print("   Install with: pip install python-dotenv")

# Add terraform directory to path to import lambda_function
sys.path.insert(0, str(Path(__file__).parent / "terraform"))

from lambda_function import lambda_handler


def create_test_event(file_paths):
    """
    Create a mock API Gateway event for testing.
    
    Args:
        file_paths: List of file paths or single file path string
    
    Returns:
        Mock event dictionary
    """
    if isinstance(file_paths, str):
        file_paths = [file_paths]
    
    # Join multiple files with comma for 'keys' param
    keys_param = ",".join(file_paths)
    
    return {
        "queryStringParameters": {
            "keys": keys_param
        }
    }


def print_separator(title=""):
    """Print a visual separator"""
    width = 80
    if title:
        print(f"\n{'=' * width}")
        print(f"  {title}")
        print(f"{'=' * width}\n")
    else:
        print(f"\n{'-' * width}\n")


def main():
    """Run local tests"""
    
    # ==================== CONFIGURATION ====================
    # Set up environment variables for local testing
    os.environ["LOCAL_MODE"] = "true"
    
    # Check which LLM provider to use
    use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
    
    # Set defaults for environment variables
    os.environ["MAX_TOKENS"] = os.environ.get("MAX_TOKENS", "4000")
    os.environ["TEMPERATURE"] = os.environ.get("TEMPERATURE", "0.1")
    
    # Verify configuration based on provider
    if use_ollama:
        # Ollama configuration
        os.environ.setdefault("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        os.environ.setdefault("OLLAMA_MODEL", "llama3.2")
        print("🦙 Using Ollama (local model)")
    else:
        # OpenAI configuration
        os.environ.setdefault("OPENAI_MODEL", "gpt-4o-mini")
        if not os.environ.get("OPENAI_API_KEY"):
            print("❌ ERROR: OPENAI_API_KEY environment variable not set!")
            print("\nPlease set it before running:")
            print('  export OPENAI_API_KEY="your-api-key-here"')
            print("\nOr create a .env file and use python-dotenv")
            print("\n💡 Alternatively, use Ollama (local, free):")
            print('  Set USE_OLLAMA=true in .env file')
            sys.exit(1)
        print("🤖 Using OpenAI API")
    
    print_separator("Lambda Function Local Testing")
    
    print("📋 Configuration:")
    print(f"  Local Mode: {os.environ.get('LOCAL_MODE')}")
    
    if use_ollama:
        print(f"  Provider: Ollama (Local)")
        print(f"  Base URL: {os.environ.get('OLLAMA_BASE_URL')}")
        print(f"  Model: {os.environ.get('OLLAMA_MODEL')}")
    else:
        print(f"  Provider: OpenAI")
        print(f"  Model: {os.environ.get('OPENAI_MODEL')}")
        print(f"  API Key: {'✓ Set' if os.environ.get('OPENAI_API_KEY') else '✗ Not Set'}")
    
    print(f"  Max Tokens: {os.environ.get('MAX_TOKENS')}")
    print(f"  Temperature: {os.environ.get('TEMPERATURE')}")
    
    # ==================== TEST CASES ====================
    
    # Test 1: Test sample (100 passengers, all essential data)
    print_separator("Test 1: Test Sample (100 Passengers)")
    
    test_files = ["log_data/log_test.json"]
    
    # Check if file exists
    for f in test_files:
        if not os.path.exists(f):
            print(f"❌ ERROR: Test file not found: {f}")
            print(f"   Current directory: {os.getcwd()}")
            print("\nAvailable files in log_data/:")
            if os.path.exists("log_data"):
                for file in os.listdir("log_data"):
                    print(f"  - {file}")
            sys.exit(1)
    
    print(f"📁 Testing with file: {test_files[0]}")
    print(f"   File size: {os.path.getsize(test_files[0]) / 1024 / 1024:.2f} MB")
    
    # Create mock event
    event = create_test_event(test_files)
    
    print("\n🚀 Invoking Lambda handler...")
    print("⏳ This may take 30-60 seconds for large files...\n")
    
    try:
        # Call the Lambda handler
        response = lambda_handler(event, None)
        
        # Parse response
        status_code = response.get("statusCode")
        body = json.loads(response.get("body", "{}"))
        
        print(f"✅ Status Code: {status_code}")
        
        if status_code == 200:
            print("\n📊 Response Summary:")
            print(f"  Mode: {body.get('mode', 'N/A')}")
            print(f"  Model: {body.get('model', 'N/A')}")
            print(f"  Files Processed: {len(body.get('files', []))}")
            
            insights = body.get("insights", {})
            
            # Display key metrics
            if insights:
                print("\n📈 Dashboard Summary:")
                dashboard = insights.get("dashboard_summary", {})
                print(f"  Total Users: {dashboard.get('users_total', 0):,}")
                print(f"  Ads Opt Out: {dashboard.get('users_ads_opt_out', 0):,}")
                print(f"  Total Clicks: {dashboard.get('ad_total_clicks', 0):,}")
                print(f"  Total Skips: {dashboard.get('ad_total_skips', 0):,}")
                print(f"  CTR: {dashboard.get('ctr', 'N/A')}")
                print(f"  Skip Rate: {dashboard.get('skip_rate', 'N/A')}")
                
                # Most clicked ad
                most_clicked = insights.get("most_clicked_ad", {})
                if most_clicked.get("creative_id"):
                    print(f"\n🎯 Most Clicked Ad:")
                    print(f"  Creative ID: {most_clicked.get('creative_id')}")
                    print(f"  Clicks: {most_clicked.get('clicks', 0):,}")
                    print(f"  Share: {most_clicked.get('share_of_all_clicks', 0):.4f}")
                
                # Data issues
                issues = insights.get("data_issues", [])
                if issues:
                    print(f"\n⚠️  Data Issues ({len(issues)}):")
                    for issue in issues[:3]:  # Show first 3
                        print(f"  - {issue}")
            
            # Save full response to file
            output_file = "test_output.json"
            with open(output_file, "w") as f:
                json.dump(body, f, indent=2)
            print(f"\n💾 Full response saved to: {output_file}")
            
        else:
            print(f"\n❌ Error Response:")
            print(json.dumps(body, indent=2))
    
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    
    # ==================== Optional: Test with multiple files ====================
    if os.path.exists("log_data/log2.json"):
        print_separator("Test 2: Multiple Log Files (OPTIONAL)")
        response_input = input("Test with multiple files (log1.json + log2.json)? [y/N]: ")
        
        if response_input.lower() == 'y':
            test_files_multi = ["log_data/log1.json", "log_data/log2.json"]
            event_multi = create_test_event(test_files_multi)
            
            print("\n🚀 Invoking Lambda handler with multiple files...")
            try:
                response = lambda_handler(event_multi, None)
                status_code = response.get("statusCode")
                body = json.loads(response.get("body", "{}"))
                
                print(f"✅ Status Code: {status_code}")
                
                output_file = "test_output_multi.json"
                with open(output_file, "w") as f:
                    json.dump(body, f, indent=2)
                print(f"💾 Full response saved to: {output_file}")
                
            except Exception as e:
                print(f"❌ ERROR: {str(e)}")
    
    print_separator("Testing Complete")
    print("✅ All tests completed successfully!\n")


if __name__ == "__main__":
    main()
