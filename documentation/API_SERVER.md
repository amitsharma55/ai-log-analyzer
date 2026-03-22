# 🌐 Local API Server

Local HTTP endpoint for testing your Lambda function without deploying to AWS.

## 🚀 Quick Start

### 1. Install Flask (Optional but Recommended)

```bash
pip install flask
# Or install all dependencies
pip install -r requirements.txt
```

### 2. Start the Server

```bash
python local_api.py
```

Server starts at: **http://localhost:8000**

### 3. Test the API

**Option A: Use the Web Interface** (Easiest)

Open [api_tester.html](api_tester.html) in your browser:
```bash
open api_tester.html  # macOS
# or just double-click the file
```

**Option B: Use cURL**

```bash
# Single file
curl "http://localhost:8000/?key=log_data/log_test.json"

# Multiple files
curl "http://localhost:8000/?keys=log_data/log_test.json,archive/log_minimal.json"

# Health check
curl "http://localhost:8000/health"
```

**Option C: Use Browser**

Just open in browser:
```
http://localhost:8000/?key=log_data/log_test.json
```

## 📚 API Endpoints

### GET /

**Main endpoint - Analyze log data**

**Query Parameters:**
- `key` - Single file path (e.g., `?key=log_data/log_test.json`)
- `keys` - Multiple files, comma-separated (e.g., `?keys=file1.json,file2.json`)

**Example Request:**
```bash
curl "http://localhost:8000/?key=log_data/log_test.json"
```

**Example Response:**
```json
{
  "mode": "local",
  "files": ["log_data/log_test.json"],
  "model": "gpt-4o-mini",
  "insights": {
    "dashboard_summary": {
      "users_total": 100,
      "users_ads_opt_out": 30,
      ...
    },
    ...
  }
}
```

### GET /health

**Health check endpoint**

**Example:**
```bash
curl "http://localhost:8000/health"
```

**Response:**
```json
{
  "status": "healthy",
  "mode": "local",
  "provider": "OpenAI",
  "model": "gpt-4o-mini"
}
```

## ⚙️ Configuration

The API server uses the same `.env` configuration as `local_test.py`:

```bash
# .env file
LOCAL_MODE=true
USE_OLLAMA=false
OPENAI_API_KEY=your-key-here
OPENAI_MODEL=gpt-4o-mini
MAX_BYTES_PER_FILE=100000
```

## 🔧 Advanced Usage

### Custom Port

```bash
python local_api.py 3000  # Run on port 3000
```

### Different File

```bash
# Test with different files
curl "http://localhost:8000/?key=archive/log_minimal.json"
```

### Multiple Files

```bash
curl "http://localhost:8000/?keys=log_data/log_test.json,archive/log_minimal.json"
```

## 🎯 Comparison with local_test.py

| Feature | local_api.py | local_test.py |
|---------|--------------|---------------|
| **Interface** | HTTP endpoint | Script |
| **Usage** | `curl` or browser | `python local_test.py` |
| **Best For** | API testing, integration | Quick validation |
| **Output** | JSON response | Console + file |
| **Flexibility** | Change files via URL | Edit script |

## 🐛 Troubleshooting

### "Connection refused"
- Make sure the server is running: `python local_api.py`
- Check if port 8000 is available
- Try a different port: `python local_api.py 3000`

### "ModuleNotFoundError: No module named 'flask'"
- Install Flask: `pip install flask`
- Or the server will fallback to basic mode (still works!)

### CORS Errors (from web apps)
The server allows all origins by default for local testing.

### API Returns Error
- Check your `.env` configuration
- Verify file paths exist
- Check server logs in terminal

## 💡 Tips

1. **Keep server running** - Leave it in a separate terminal
2. **Use web interface** - Easiest way to test (`api_tester.html`)
3. **Check health first** - `curl http://localhost:8000/health`
4. **View logs** - Server logs appear in terminal
5. **Test small files first** - Use `log_data/log_test.json` initially

## 🔄 Integration Testing

This is perfect for:
- Testing API Gateway integration locally
- Frontend development without deploying
- Debugging request/response flow
- CI/CD testing pipelines
- Load testing with tools like `ab` or `wrk`

## 📊 Example Workflow

```bash
# Terminal 1: Start server
python local_api.py

# Terminal 2: Test
curl "http://localhost:8000/?key=log_data/log_test.json" | jq .

# Or just open api_tester.html in browser!
```

## 🚀 Next Steps

Once local testing is complete:
1. Deploy to AWS with Terraform
2. Replace local endpoint with API Gateway URL
3. Same Lambda code works in both environments!

---

**Happy Testing!** 🎉
