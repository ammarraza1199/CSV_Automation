"""
Quick verification script for Gemini LLM Provider in GENQUANTAA CSV Copilot.
"""
import os
import sys
import json
import httpx

API_KEY = os.environ.get("GOOGLE_API_KEY", "")
MODEL = "gemini-flash-lite-latest"

print("=" * 60)
print(f"Testing Google Gemini API with model: {MODEL}")
print(f"Key preview: {API_KEY[:8]}...{API_KEY[-4:]}")
print("=" * 60)

url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

payload = {
    "contents": [
        {
            "parts": [
                {
                    "text": (
                        "You are a GxP CSV Requirements Engineer. "
                        "Extract 1 requirement from this text: 'The system shall maintain an immutable audit trail.' "
                        "Respond ONLY with valid JSON having keys: requirements (list with req_id, statement, category)."
                    )
                }
            ]
        }
    ],
    "generationConfig": {
        "responseMimeType": "application/json",
        "temperature": 0.2,
    },
}

try:
    with httpx.Client(timeout=20.0) as client:
        res = client.post(url, json=payload)
        print(f"HTTP Status: {res.status_code}")
        if res.status_code == 200:
            data = res.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            print("\n[SUCCESS] Response received from Gemini:")
            print(json.dumps(json.loads(content), indent=2))
        else:
            print(f"[ERROR] Body: {res.text}")
except Exception as exc:
    print(f"[FATAL] Error calling Gemini: {exc}")

