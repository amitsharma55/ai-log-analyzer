import json
import os
import boto3
from botocore.exceptions import ClientError

# Initialize AWS clients (will be None in local mode)
try:
    s3 = boto3.client("s3")
    bedrock = boto3.client("bedrock-runtime")  # uses Lambda's region by default
except Exception:
    s3 = None
    bedrock = None

# OpenAI/Ollama client (optional, for local testing)
try:
    from openai import OpenAI
    
    # Check if using Ollama (local model) or OpenAI
    use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
    
    if use_ollama:
        # Ollama uses OpenAI-compatible API
        ollama_base_url = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        openai_client = OpenAI(
            base_url=ollama_base_url,
            api_key="ollama"  # Ollama doesn't need a real API key
        )
    else:
        # Standard OpenAI
        openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
except ImportError:
    openai_client = None


def _response(status_code: int, body: dict):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
            "Access-Control-Allow-Methods": "GET,OPTIONS"
        },
        "body": json.dumps(body),
    }


def _safe_int(v, default):
    try:
        return int(v)
    except Exception:
        return default


def _safe_float(v, default):
    try:
        return float(v)
    except Exception:
        return default


def _extract_bedrock_json(response: dict, expected_tool_name: str):
    """
    Prefer toolUse -> input (structured). If not present, try parsing text as JSON.
    """
    try:
        blocks = response["output"]["message"]["content"]
    except Exception:
        return None, "Missing output.message.content in Bedrock response"

    tool_input = None
    text_out = None

    for b in blocks:
        if "toolUse" in b:
            tu = b["toolUse"]
            if tu.get("name") == expected_tool_name:
                tool_input = tu.get("input")
                break
        if "text" in b and text_out is None:
            text_out = b.get("text")

    if tool_input is not None:
        return tool_input, None

    if text_out:
        try:
            return json.loads(text_out), None
        except Exception as e:
            return None, f"Model returned non-JSON text: {str(e)}"

    return None, "No toolUse or text content returned by model"


def _read_local_file(file_path: str, max_bytes: int):
    """
    Read a local file for testing purposes.
    Returns (content_text, is_truncated)
    """
    try:
        with open(file_path, 'rb') as f:
            raw = f.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raw = raw[:max_bytes]
                is_truncated = True
            else:
                is_truncated = False
            text = raw.decode("utf-8", errors="replace")
            return text, is_truncated
    except Exception as e:
        raise Exception(f"Failed to read local file {file_path}: {str(e)}")


def _call_openai(system_prompt: str, user_prompt: str, tool_schema: dict, tool_name: str, max_tokens: int, temperature: float):
    """
    Call OpenAI/Ollama API with function calling (similar to Bedrock's toolUse).
    Returns (json_result, error_message)
    """
    if not openai_client:
        return None, "OpenAI/Ollama client not available. Install openai package."
    
    use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
    model = os.environ.get("OLLAMA_MODEL" if use_ollama else "OPENAI_MODEL", "llama3.2" if use_ollama else "gpt-4o")
    
    try:
        # Try function calling first (OpenAI supports, some Ollama models may not)
        try:
            response = openai_client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                functions=[{
                    "name": tool_name,
                    "description": "Return the dashboard analytics JSON in the required schema.",
                    "parameters": tool_schema
                }],
                function_call={"name": tool_name},
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            message = response.choices[0].message
            
            # Check if function was called
            if message.function_call:
                try:
                    result = json.loads(message.function_call.arguments)
                    return result, None
                except json.JSONDecodeError as e:
                    return None, f"Failed to parse function call arguments: {str(e)}"
            
            # Fallback: try parsing content as JSON
            if message.content:
                try:
                    return json.loads(message.content), None
                except json.JSONDecodeError as e:
                    return None, f"Response is not valid JSON: {str(e)}"
            
            return None, "No function call or content in response"
            
        except Exception as func_error:
            # Function calling not supported (common with Ollama) - fallback to regular chat
            if use_ollama or "functions" in str(func_error).lower():
                response = openai_client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                
                message = response.choices[0].message
                if message.content:
                    # Try to extract JSON from response (may have markdown code blocks)
                    content = message.content.strip()
                    
                    # Debug: Log what we got (helpful for troubleshooting)
                    if not content:
                        return None, "Model returned empty response. Try increasing MAX_TOKENS or using a different model."
                    
                    # Remove markdown code blocks if present
                    if content.startswith("```json"):
                        content = content[7:]  # Remove ```json
                    elif content.startswith("```"):
                        content = content[3:]  # Remove ```
                    
                    if content.endswith("```"):
                        content = content[:-3]  # Remove trailing ```
                    
                    content = content.strip()
                    
                    try:
                        return json.loads(content), None
                    except json.JSONDecodeError as e:
                        # Return partial content for debugging
                        preview = content[:500] if len(content) > 500 else content
                        return None, f"Failed to parse JSON from response: {str(e)}\nModel output preview: {preview}"
                
                return None, "No content in response"
            else:
                raise  # Re-raise if it's a different error
        
    except Exception as e:
        model_type = "Ollama" if use_ollama else "OpenAI"
        return None, f"{model_type} API error: {str(e)}"


def lambda_handler(event, context):
    # Example call:
    # GET https://.../prod/?key=folder/file1.json
    # or multiple:
    # GET https://.../prod/?keys=a.json,b.json
    
    # LOCAL_MODE: Set to 'true' to use local files + OpenAI for testing
    local_mode = os.environ.get("LOCAL_MODE", "false").lower() == "true"
    
    params = (event or {}).get("queryStringParameters") or {}
    bucket = os.environ.get("BUCKET_NAME")
    model_id = os.environ.get("BEDROCK_MODELID")

    if not local_mode:
        # Production mode: require AWS configuration
        if not bucket or not model_id:
            return _response(500, {"error": "Missing BUCKET_NAME or BEDROCK_MODELID env vars"})
    else:
        # Local mode: verify LLM provider configuration
        use_ollama = os.environ.get("USE_OLLAMA", "false").lower() == "true"
        
        if not use_ollama and not os.environ.get("OPENAI_API_KEY"):
            return _response(500, {"error": "LOCAL_MODE=true requires OPENAI_API_KEY env var (or set USE_OLLAMA=true)"})

    key = params.get("key")
    keys = params.get("keys")

    if keys and not key:
        key_list = [k.strip() for k in keys.split(",") if k.strip()]
    elif key:
        key_list = [key.strip()]
    else:
        return _response(
            400,
            {
                "error": "Provide query param 'key' (single object) or 'keys' (comma-separated).",
                "example": "?key=sample.json  OR  ?keys=a.json,b.json",
            },
        )

    # Read up to ~200KB per file by default.
    max_bytes_per_file = _safe_int(os.environ.get("MAX_BYTES_PER_FILE", "200000"), 200_000)

    file_texts = []
    truncated_files = []

    for k in key_list:
        if local_mode:
            # Local mode: read from filesystem
            try:
                text, is_truncated = _read_local_file(k, max_bytes_per_file)
                if is_truncated:
                    truncated_files.append(k)
                file_texts.append(f'{{"file_path":{json.dumps(k)},"content":{json.dumps(text)}}}')
            except Exception as e:
                return _response(404, {"error": f"Failed to read local file: {k}", "details": str(e)})
        else:
            # Production mode: read from S3
            try:
                obj = s3.get_object(Bucket=bucket, Key=k)
                raw = obj["Body"].read(max_bytes_per_file + 1)  # +1 to detect truncation
                if len(raw) > max_bytes_per_file:
                    raw = raw[:max_bytes_per_file]
                    truncated_files.append(f"s3://{bucket}/{k}")

                text = raw.decode("utf-8", errors="replace")
                file_texts.append(f'{{"s3_uri":"s3://{bucket}/{k}","content":{json.dumps(text)}}}')
            except ClientError as e:
                return _response(404, {"error": f"Failed to read S3 object: s3://{bucket}/{k}", "details": str(e)})

    combined = "[" + ",".join(file_texts) + "]"

    # ---------------------------
    # 1) SYSTEM PROMPT
    # ---------------------------
    system_prompt = (
        "You are a data analysis assistant. "
        "Your job is to read the JSON log dataset provided by the user and output a SINGLE JSON object "
        "that matches the exact schema. "
        "Strict rules: "
        "(1) Output must be valid JSON only (no markdown, no extra text). "
        "(2) Do not invent values; compute from the dataset only. "
        "(3) If something cannot be computed, set it to null and add a short reason to data_issues[]. "
        "(4) Round rate/share fields to 4 decimal places. "
        "(5) least_clicked_ad is the minimum clicks among creatives with >=1 click."
    )

    # ---------------------------
    # 2) USER PROMPT (your schema + rules)
    # ---------------------------
    user_prompt = f"""
Analyze the dataset and return ONLY the JSON object in the exact schema below.

DATASET (array of objects; each object contains s3_uri and content as a string):
{combined}

IMPORTANT:
- The 'content' field contains raw JSON text. Parse it as JSON to analyze it.
- Some files might be truncated; if truncation prevents accurate results, set fields to null and add an issue note.

OUTPUT SCHEMA (must match EXACTLY):
{{
  "source": {{
    "file_id": string|null,
    "generation_date": string|null,
    "schema_version": string|null,
    "total_pax_records": number|null
  }},
  "dashboard_summary": {{
    "users_total": number,
    "users_ads_opt_out": number,
    "users_ads_eligible": number,
    "users_do_not_disturb": number,
    "users_marketing_opt_in": number,
    "ad_total_impressions": number|null,
    "ad_total_clicks": number,
    "ad_total_skips": number,
    "ctr": number|null,
    "skip_rate": number|null
  }},
  "most_clicked_ad": {{
    "creative_id": string|null,
    "clicks": number|null,
    "share_of_all_clicks": number|null
  }},
  "least_clicked_ad": {{
    "definition": "least clicks among creatives with >=1 click in this dataset",
    "creative_id": string|null,
    "clicks": number|null,
    "share_of_all_clicks": number|null
  }},
  "skip_based_suppression_candidates": [
    {{
      "creative_id": string,
      "skips": number,
      "share_of_skips": number
    }}
  ],
  "persona_top_clicked_ads": [
    {{
      "persona": string,
      "users": number,
      "users_pct": number,
      "total_clicks": number,
      "top_clicked_ads": [
        {{
          "creative_id": string,
          "clicks": number,
          "share_of_persona_clicks": number
        }}
      ]
    }}
  ],
  "data_issues": []
}}

COMPUTATION RULES:
A) Find passengers in an array named "pax_records" if it exists; otherwise infer passenger list by scanning likely passenger arrays/objects in the dataset.
B) users_total = total passengers.
C) users_ads_opt_out = count passengers where consent_management.ads_opt_out == true.
D) users_ads_eligible = users_total - users_ads_opt_out.
E) users_do_not_disturb = count passengers where pax_core.do_not_disturb == true (or equivalent if present).
F) users_marketing_opt_in = count passengers where consent_management.marketing_opt_in == true.
G) ad_total_clicks, ad_total_skips:
   - Sum across passengers from ad event fields (e.g., ife_high_resolution_stream.ad_events.*).
H) ad_total_impressions:
   - Use explicit impressions if present. If not present, set to null (do NOT guess).
I) ctr = ad_total_clicks / ad_total_impressions (null if denominator null/0).
J) skip_rate = ad_total_skips / ad_total_impressions (null if denominator null/0).
K) Determine total clicks per creative_id by counting occurrences in per-passenger click lists or per-event click records.
L) most_clicked_ad = creative with max clicks. share_of_all_clicks = clicks / ad_total_clicks.
M) least_clicked_ad = creative with min clicks among creatives with >=1 click.
N) skip_based_suppression_candidates:
   - total skips per creative_id; return top 4 by skips desc; share_of_skips = skips / ad_total_skips.
O) persona_top_clicked_ads:
   - Group by predictive_analytics_output.persona_niche (or equivalent).
   - users_pct = users / users_total.
   - total_clicks = clicks from that persona’s passengers.
   - top_clicked_ads = top 3 creatives by clicks within that persona.
   - share_of_persona_clicks = creative_clicks / total_clicks for that persona.
P) Round shares/rates to 4 decimals.

Return only JSON.
""".strip()

    # Tool schema to enforce structured JSON output.
    # This increases reliability vs free-form JSON text.
    tool_name = "return_dashboard_json"
    tool_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": [
            "source",
            "dashboard_summary",
            "most_clicked_ad",
            "least_clicked_ad",
            "skip_based_suppression_candidates",
            "persona_top_clicked_ads",
            "data_issues",
        ],
        "properties": {
            "source": {
                "type": "object",
                "additionalProperties": False,
                "required": ["file_id", "generation_date", "schema_version", "total_pax_records"],
                "properties": {
                    "file_id": {"type": ["string", "null"]},
                    "generation_date": {"type": ["string", "null"]},
                    "schema_version": {"type": ["string", "null"]},
                    "total_pax_records": {"type": ["number", "null"]},
                },
            },
            "dashboard_summary": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "users_total",
                    "users_ads_opt_out",
                    "users_ads_eligible",
                    "users_do_not_disturb",
                    "users_marketing_opt_in",
                    "ad_total_impressions",
                    "ad_total_clicks",
                    "ad_total_skips",
                    "ctr",
                    "skip_rate",
                ],
                "properties": {
                    "users_total": {"type": "number"},
                    "users_ads_opt_out": {"type": "number"},
                    "users_ads_eligible": {"type": "number"},
                    "users_do_not_disturb": {"type": "number"},
                    "users_marketing_opt_in": {"type": "number"},
                    "ad_total_impressions": {"type": ["number", "null"]},
                    "ad_total_clicks": {"type": "number"},
                    "ad_total_skips": {"type": "number"},
                    "ctr": {"type": ["number", "null"]},
                    "skip_rate": {"type": ["number", "null"]},
                },
            },
            "most_clicked_ad": {
                "type": "object",
                "additionalProperties": False,
                "required": ["creative_id", "clicks", "share_of_all_clicks"],
                "properties": {
                    "creative_id": {"type": ["string", "null"]},
                    "clicks": {"type": ["number", "null"]},
                    "share_of_all_clicks": {"type": ["number", "null"]},
                },
            },
            "least_clicked_ad": {
                "type": "object",
                "additionalProperties": False,
                "required": ["definition", "creative_id", "clicks", "share_of_all_clicks"],
                "properties": {
                    "definition": {"type": "string"},
                    "creative_id": {"type": ["string", "null"]},
                    "clicks": {"type": ["number", "null"]},
                    "share_of_all_clicks": {"type": ["number", "null"]},
                },
            },
            "skip_based_suppression_candidates": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["creative_id", "skips", "share_of_skips"],
                    "properties": {
                        "creative_id": {"type": "string"},
                        "skips": {"type": "number"},
                        "share_of_skips": {"type": "number"},
                    },
                },
            },
            "persona_top_clicked_ads": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["persona", "users", "users_pct", "total_clicks", "top_clicked_ads"],
                    "properties": {
                        "persona": {"type": "string"},
                        "users": {"type": "number"},
                        "users_pct": {"type": "number"},
                        "total_clicks": {"type": "number"},
                        "top_clicked_ads": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["creative_id", "clicks", "share_of_persona_clicks"],
                                "properties": {
                                    "creative_id": {"type": "string"},
                                    "clicks": {"type": "number"},
                                    "share_of_persona_clicks": {"type": "number"},
                                },
                            },
                        },
                    },
                },
            },
            "data_issues": {"type": "array", "items": {"type": "string"}},
        },
    }

    max_tokens = _safe_int(os.environ.get("MAX_TOKENS", "1500"), 1500)
    temperature = _safe_float(os.environ.get("TEMPERATURE", "0.1"), 0.1)
    top_p = _safe_float(os.environ.get("TOP_P", "0.9"), 0.9)

    # If you want to disable tool schema enforcement (fallback to prompt-only),
    # set USE_TOOL_SCHEMA=false in env vars.
    use_tool_schema = os.environ.get("USE_TOOL_SCHEMA", "true").lower() == "true"

    insights_json = None
    parse_issue = None

    if local_mode:
        # ==================== OPENAI MODE (LOCAL TESTING) ====================
        insights_json, parse_issue = _call_openai(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            tool_schema=tool_schema,
            tool_name=tool_name,
            max_tokens=max_tokens,
            temperature=temperature
        )
    else:
        # ==================== BEDROCK MODE (PRODUCTION) ====================
        try:
            request_kwargs = {
                "modelId": model_id,
                "system": [{"text": system_prompt}],
                "messages": [
                    {"role": "user", "content": [{"text": user_prompt}]}
                ],
                "inferenceConfig": {
                    "maxTokens": max_tokens,
                    "temperature": temperature,
                    "topP": top_p,
                },
            }

            if use_tool_schema:
                request_kwargs["toolConfig"] = {
                    "tools": [
                        {
                            "toolSpec": {
                                "name": tool_name,
                                "description": "Return the dashboard analytics JSON in the required schema.",
                                "inputSchema": {"json": tool_schema},
                            }
                        }
                    ],
                    "toolChoice": {"tool": {"name": tool_name}},
                }

            response = bedrock.converse(**request_kwargs)
            insights_json, parse_issue = _extract_bedrock_json(response, tool_name)

        except ClientError as e:
            # Common case: some models may reject toolConfig/strict schema.
            # If tool schema is enabled and fails, retry once without toolConfig.
            msg = str(e)
            if use_tool_schema:
                try:
                    response = bedrock.converse(
                        modelId=model_id,
                        system=[{"text": system_prompt}],
                        messages=[{"role": "user", "content": [{"text": user_prompt}]}],
                        inferenceConfig={
                            "maxTokens": max_tokens,
                            "temperature": temperature,
                            "topP": top_p,
                        },
                    )
                    # Parse text-only JSON
                    insights_json, parse_issue = _extract_bedrock_json(response, tool_name)
                except ClientError as e2:
                    return _response(500, {"error": "Bedrock invocation failed (tool + fallback)", "details": str(e2)})
            else:
                return _response(500, {"error": "Bedrock invocation failed", "details": msg})

    # Fallback safety object if something went wrong
    if insights_json is None:
        insights_json = {
            "source": {
                "file_id": None,
                "generation_date": None,
                "schema_version": None,
                "total_pax_records": None,
            },
            "dashboard_summary": {
                "users_total": 0,
                "users_ads_opt_out": 0,
                "users_ads_eligible": 0,
                "users_do_not_disturb": 0,
                "users_marketing_opt_in": 0,
                "ad_total_impressions": None,
                "ad_total_clicks": 0,
                "ad_total_skips": 0,
                "ctr": None,
                "skip_rate": None,
            },
            "most_clicked_ad": {"creative_id": None, "clicks": None, "share_of_all_clicks": None},
            "least_clicked_ad": {
                "definition": "least clicks among creatives with >=1 click in this dataset",
                "creative_id": None,
                "clicks": None,
                "share_of_all_clicks": None,
            },
            "skip_based_suppression_candidates": [],
            "persona_top_clicked_ads": [],
            "data_issues": [parse_issue or "Unknown parsing issue"],
        }

    # If truncation happened, surface it as a data issue (helps debugging accuracy)
    if truncated_files:
        insights_json.setdefault("data_issues", [])
        insights_json["data_issues"].append(
            f"One or more input files were truncated at {max_bytes_per_file} bytes: {', '.join(truncated_files)}"
        )

    # Build response based on mode
    if local_mode:
        return _response(
            200,
            {
                "mode": "local",
                "files": key_list,
                "model": os.environ.get("OPENAI_MODEL", "gpt-4o"),
                "insights": insights_json,
            },
        )
    else:
        return _response(
            200,
            {
                "bucket": bucket,
                "keys": key_list,
                "model_id": model_id,
                "insights": insights_json,
            },
        )
