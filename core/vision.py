"""
core/vision.py - Updated Vision Pipeline for LocalRabbit
Uses Ollama API /api/generate endpoint with 'images' parameter for llava model.
"""
import requests
import base64
import json
import sys
from PIL import ImageGrab
import io

def capture_screen_base64():
    """Capture current screen and return as base64 string."""
    screenshot = ImageGrab.grab()
    buffer = io.BytesIO()
    screenshot.save(buffer, format='PNG')
    buffer.seek(0)
    return base64.b64encode(buffer.read()).decode('utf-8')

def query_vision_ollama(base64_image, prompt="Describe what you see in this image in detail."):
    """
    Call Ollama API /api/generate endpoint with images parameter.
    Uses the llava model for vision tasks.
    """
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": "llava",
        "prompt": prompt,
        "images": [base64_image],
        "stream": False
    }
    response = requests.post(url, json=payload, timeout=120)
    return response

def run_vision_pipeline():
    """Run the complete vision pipeline end-to-end."""
    print("=" * 60)
    print("LocalRabbit Vision Pipeline - Ollama llava")
    print("=" * 60)
    
    # Step 1: Read the base64 file
    print("\n[Step 1] Reading base64 file from project directory...")
    base64_file = 'C:/Users/dbshe/Desktop/localrabbit/vision_b64.txt'
    base64_content = open(base64_file).read().strip()
    print(f"  Base64 file loaded: {len(base64_content)} chars")
    print(f"  First 50 chars: {base64_content[:50]}")
    
    # Step 2: Capture a real screenshot for vision analysis
    print("\n[Step 2] Capturing screen for vision analysis...")
    screen_b64 = capture_screen_base64()
    print(f"  Screenshot captured: {len(screen_b64)} chars of base64")
    
    # Step 3: Call Ollama /api/generate with images parameter
    print("\n[Step 3] Calling Ollama API /api/generate with llava model...")
    print(f"  URL: http://localhost:11434/api/generate")
    print(f"  Model: llava")
    print(f"  Images: 1 base64-encoded PNG screenshot")
    
    response = query_vision_ollama(screen_b64)
    print(f"  Response status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n{'=' * 60}")
        print("VISION PIPELINE RESULT")
        print(f"{'=' * 60}")
        print(f"Model: {result.get('model', 'N/A')}")
        print(f"\nDescription:\n{result.get('response', 'No response')}")
        if 'total_duration' in result:
            dur = result['total_duration'] / 1e9
            print(f"\nProcessing time: {dur:.2f} seconds")
        print(f"{'=' * 60}")
    else:
        print(f"  Error: {response.status_code}")
        print(f"  {response.text}")

if __name__ == "__main__":
    run_vision_pipeline()
