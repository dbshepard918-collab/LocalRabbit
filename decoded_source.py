"""
core/vision.py - Vision and text model queries via Ollama

Provides base64 encoding utilities and vision model integration for the
LocalRabbit project. Supports both file-based and in-memory image encoding
for the Ollama llava vision pipeline.

Based on research from Google AI, GitHub, and llava documentation:
- Images must be base64 encoded (no data URI prefix) for Ollama API
- PNG/JPEG formats are supported; JPEG is preferred for smaller payload
- Images should be resized to reduce latency (max 512-768px recommended)
- The Ollama /api/generate endpoint accepts images as base64 strings in array
"""
import os
import json
import base64
import requests
import re
from io import BytesIO

OLLAMA_URL = os.environ.get('OLLAMA_URL', 'http://localhost:11434')


# ============================================================
# Base64 Encoding Utilities
# ============================================================

def encode_image(image_path):
    """Encode an image file to base64 string for Ollama vision API."""
    with open(image_path, 'rb') as f:
        return base64.b64encode(f.read()).decode('utf-8')


def encode_image_bytes(image_bytes):
    """Encode raw image bytes to base64 string."""
    return base64.b64encode(image_bytes).decode('utf-8')


def encode_pil_image(pil_image, format="PNG", quality=85, max_dim=None):
    """Encode a PIL Image object to base64 string for vision model.
    
    This is the recommended method for in-memory screenshot encoding.
    Based on llava best practices: resize large images and use JPEG for
    faster transmission while maintaining visual quality.
    
    Args:
        pil_image: PIL Image object (e.g., from ImageGrab.grab())
        format: Image format - "PNG" for lossless, "JPEG" for smaller size
        quality: JPEG quality (1-100), ignored for PNG
        max_dim: Maximum dimension (width or height). Recommended: 512-768.
    
    Returns:
        Base64 encoded string of the image data
    """
    if max_dim is not None:
        w, h = pil_image.size
        if w > max_dim or h > max_dim:
            ratio = min(max_dim / w, max_dim / h)
            new_size = (int(w * ratio), int(h * ratio))
            pil_image = pil_image.resize(new_size)
    
    buffer = BytesIO()
    save_kwargs = {"format": format}
    if format.upper() == "JPEG":
        save_kwargs["quality"] = quality
    pil_image.save(buffer, **save_kwargs)
    return base64.b64encode(buffer.getvalue()).decode('utf-8')


def encode_numpy_image(np_image, format=".jpg", quality=80):
    """Encode a numpy/OpenCV image array to base64 string.
    
    Used by the screen recorder module which captures frames via cv2.
    """
    try:
        import cv2
    except ImportError:
        raise ImportError("OpenCV (cv2) required. pip install opencv-python")
    
    encode_params = []
    if format.lower() in [".jpg", ".jpeg"]:
        encode_params = [cv2.IMWRITE_JPEG_QUALITY, quality]
    elif format.lower() == ".png":
        encode_params = [cv2.IMWRITE_PNG_COMPRESSION, 6]
    
    _, buffer = cv2.imencode(format, np_image, encode_params)
    return base64.b64encode(buffer).decode('utf-8')


# ============================================================
# Vision Model Queries
# ============================================================

def query_vision_model(prompt, image_path, model='llava'):
    """Query Ollama vision model with an image file."""
    url = f'{OLLAMA_URL}/api/generate'
    payload = {
        'model': model,
        'prompt': prompt,
        'images': [encode_image(image_path)],
        'stream': False
    }
    try:
        r = requests.post(url, json=payl