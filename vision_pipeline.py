import requests
import json
import sys

# Step 1: Read the base64 image data
base64_data = open('C:/Users/dbshe/Desktop/localrabbit/vision_b64.txt', 'r').read().strip()
print(f"[Step 1] Base64 data loaded: {len(base64_data)} chars")

# Step 2: Call Ollama API /api/generate with images parameter for llava model
url = "http://localhost:11434/api/generate"
payload = {
    "model": "llava",
    "prompt": "Describe this image in detail. What do you see?",
    "images": [base64_data],
    "stream": False
}

print(f"[Step 2] Calling Ollama API at {url} with llava model...")
print(f"[Step 2] Payload: model=llava, prompt length={len(payload['prompt'])}, images=1 base64 string")

try:
    response = requests.post(url, json=payload, timeout=120)
    print(f"[Step 2] Response status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n[Step 3] === VISION PIPELINE RESULT ===")
        print(f"Model: {result.get('model', 'N/A')}")
        print(f"Response:\n{result.get('response', 'No response')}")
        if 'total_duration' in result:
            print(f"Duration: {result['total_duration']/1e9:.2f}s")
        print(f"=== END RESULT ===")
    else:
        print(f"Error: {response.status_code} - {response.text}")
except Exception as e:
    print(f"Error: {e}")
