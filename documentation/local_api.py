#!/usr/bin/env python3
"""
Local API server for testing Lambda function.
Mimics API Gateway behavior - call Lambda via HTTP endpoints.

Usage:
    python local_api.py
    
Then test with:
    http://localhost:8000/?key=log_data/log_test.json
    http://localhost:8000/?keys=log_data/log_test.json,log_data/other.json
"""

import json
import sys
from pathlib import Path

# Load environment from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("✓ Loaded configuration from .env file")
except ImportError:
    print("ℹ️  python-dotenv not installed. Using system environment variables.")

# Add terraform directory to path to import lambda_function
sys.path.insert(0, str(Path(__file__).parent / "terraform"))

from lambda_function import lambda_handler

# Try Flask first, fallback to http.server if not available
try:
    from flask import Flask, request, jsonify
    USE_FLASK = True
except ImportError:
    USE_FLASK = False
    print("⚠️  Flask not installed. Install with: pip install flask")
    print("   Falling back to basic HTTP server...")


if USE_FLASK:
    # ==================== Flask-based Server (Recommended) ====================
    app = Flask(__name__)
    
    @app.route('/', methods=['GET'])
    def analyze():
        """
        Main endpoint - mimics API Gateway GET request.
        
        Query Parameters:
            key: Single file path (e.g., ?key=log_data/log_test.json)
            keys: Multiple files, comma-separated (e.g., ?keys=file1.json,file2.json)
        
        Returns:
            JSON response from Lambda function
        """
        # Create API Gateway-style event from query parameters
        event = {
            "queryStringParameters": dict(request.args)
        }
        
        # Call Lambda handler
        response = lambda_handler(event, None)
        
        # Extract status code and body
        status_code = response.get("statusCode", 200)
        body = json.loads(response.get("body", "{}"))
        
        # Return as Flask response
        return jsonify(body), status_code
    
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint"""
        import os
        use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
        
        return jsonify({
            "status": "healthy",
            "mode": "local",
            "provider": "Ollama" if use_ollama else "OpenAI",
            "model": os.environ.get("OLLAMA_MODEL" if use_ollama else "OPENAI_MODEL", "unknown")
        }), 200
    
    def run_flask_server(host='127.0.0.1', port=8000):
        """Run Flask development server"""
        import os
        
        print("\n" + "=" * 80)
        print("🚀 Local API Server Starting")
        print("=" * 80)
        
        use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
        local_mode = os.environ.get("LOCAL_MODE", "true").lower() == "true"
        
        print(f"\n📋 Configuration:")
        print(f"   Local Mode: {local_mode}")
        print(f"   Provider: {'Ollama' if use_ollama else 'OpenAI'}")
        if use_ollama:
            print(f"   Model: {os.environ.get('OLLAMA_MODEL', 'llama3.2')}")
        else:
            print(f"   Model: {os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')}")
        
        print(f"\n🌐 Server running at: http://{host}:{port}")
        print(f"\n📚 Example requests:")
        print(f"   Single file:")
        print(f"     http://{host}:{port}/?key=log_data/log_test.json")
        print(f"\n   Multiple files:")
        print(f"     http://{host}:{port}/?keys=log_data/log_test.json,log_data/other.json")
        print(f"\n   Health check:")
        print(f"     http://{host}:{port}/health")
        print(f"\n💡 Press Ctrl+C to stop")
        print("=" * 80 + "\n")
        
        app.run(host=host, port=port, debug=False)
    
    if __name__ == "__main__":
        # Parse command line arguments
        import sys
        port = 8000
        if len(sys.argv) > 1:
            try:
                port = int(sys.argv[1])
            except ValueError:
                print(f"Invalid port: {sys.argv[1]}, using default 8000")
        
        run_flask_server(port=port)

else:
    # ==================== Fallback: Basic HTTP Server ====================
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from urllib.parse import urlparse, parse_qs
    
    class LambdaHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            """Handle GET requests"""
            parsed = urlparse(self.path)
            query_params = {k: v[0] if len(v) == 1 else v for k, v in parse_qs(parsed.query).items()}
            
            if parsed.path == '/health':
                import os
                use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
                
                response_body = {
                    "status": "healthy",
                    "mode": "local",
                    "provider": "Ollama" if use_ollama else "OpenAI"
                }
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(response_body).encode())
                return
            
            # Create API Gateway-style event
            event = {"queryStringParameters": query_params}
            
            # Call Lambda handler
            response = lambda_handler(event, None)
            
            # Send response
            status_code = response.get("statusCode", 200)
            body = response.get("body", "{}")
            
            self.send_response(status_code)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(body.encode())
        
        def log_message(self, format, *args):
            """Custom log format"""
            print(f"[{self.log_date_time_string()}] {format % args}")
    
    if __name__ == "__main__":
        port = 8000
        if len(sys.argv) > 1:
            try:
                port = int(sys.argv[1])
            except ValueError:
                pass
        
        print("\n" + "=" * 80)
        print("🚀 Local API Server Starting (Basic Mode)")
        print("=" * 80)
        print(f"\n🌐 Server running at: http://127.0.0.1:{port}")
        print(f"\n💡 Install Flask for better experience: pip install flask")
        print(f"\n📚 Example: http://127.0.0.1:{port}/?key=log_data/log_test.json")
        print(f"\n💡 Press Ctrl+C to stop")
        print("=" * 80 + "\n")
        
        server = HTTPServer(('127.0.0.1', port), LambdaHandler)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n\n🛑 Server stopped")
            server.shutdown()
