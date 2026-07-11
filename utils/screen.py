"""
utils/screen.py - Screen capture utility

Captures screenshots of the current display for vision model analysis.
Supports both file-based capture and direct base64 encoding for the
Ollama llava vision pipeline.
"""
import os
import time
import base64
from datetime import datetime
from io import BytesIO

try:
    import mss
    import mss.tools
except ImportError:
    print("[WARN] mss not installed. Run: pip install mss")
    mss = None

try:
    from PIL import Image, ImageGrab
except ImportError:
    print("[WARN] Pillow not installed. Run: pip install Pillow")
    Image = None
    ImageGrab = None


def capture_screen(path="screenshots/screen.png", monitor_number=1):
    """Capture screenshot and save to file.
    
    Args:
        path: Output file path
        monitor_number: Monitor index (1 = primary)
    
    Returns:
        File path on success, None on failure
    """
    if mss is None:
        print("[ERROR] mss library not available")
        return None
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else "screenshots", exist_ok=True)
    try:
        with mss.mss() as sct:
            monitor = sct.monitors[monitor_number]
            screenshot = sct.grab(monitor)
            mss.tools.to_png(screenshot.rgb, screenshot.size, output=path)
        return path
    except Exception as e:
        print(f"[ERROR] Screen capture failed: {e}")
        return None


def capture_screen_base64(monitor_number=1, max_dim=512, format="PNG", quality=85):
    """Capture screenshot and return as base64 string for vision model.
    
    This is the primary function for the screen-to-vision pipeline.
    Captures the screen, resizes for optimal vision model processing,
    and returns base64-encoded image data ready for Ollama llava API.
    
    Args:
        monitor_number: Monitor index (1 = primary)
        max_dim: Maximum dimension for resize (512-768 recommended for llava)
        format: Image format ("PNG" or "JPEG")
        quality: JPEG quality (1-100), ignored for PNG
    
    Returns:
        Base64 encoded string on success, None on failure
    """
    try:
        # Try PIL ImageGrab first (simpler, cross-platform)
        if ImageGrab is not None:
            img = ImageGrab.grab()
        elif mss is not None:
            with mss.mss() as sct:
                monitor = sct.monitors[monitor_number]
                screenshot = sct.grab(monitor)
                img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        else:
            print("[ERROR] No screen capture library available")
            return None
        
        # Resize for faster vision model processing
        if max_dim is not None:
            w, h = img.size
            if w > max_dim or h > max_dim:
                ratio = min(max_dim / w, max_dim / h)
                new_size = (int(w * ratio), int(h * ratio))
                img = img.resize(new_size, Image.LANCZOS)
        
        # Encode to base64
        buffer = BytesIO()
        save_kwargs = {"format": format}
        if format.upper() == "JPEG":
            save_kwargs["quality"] = quality
        img.save(buffer, **save_kwargs)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    except Exception as e:
        print(f"[ERROR] Screen capture to base64 failed: {e}")
        return None


def capture_screen_region(x, y, width, height, path="screenshots/region.png"):
    """Capture a specific screen region and save to file."""
    if mss is None:
        return None
    os.makedirs(os.path.dirname(path) if os.path.dirname(path) else "screenshots", exist_ok=True)
    try:
        with mss.mss() as sct:
            region = {"top": y, "left": x, "width": width, "height": height}
            screenshot = sct.grab(region)
            mss.tools.to_png(screenshot.rgb, screenshot.size, output=path)
        return path
    except Exception as e:
        print(f"[ERROR] Region capture failed: {e}")
        return None


def capture_region_base64(x, y, width, height, max_dim=512, format="PNG"):
    """Capture a screen region and return as base64 string.
    
    Args:
        x, y: Top-left corner coordinates
        width, height: Region dimensions
        max_dim: Maximum dimension for resize
        format: Image format
    
    Returns:
        Base64 encoded string on success, None on failure
    """
    try:
        if ImageGrab is not None:
            img = ImageGrab.grab(bbox=(x, y, x + width, y + height))
        elif mss is not None:
            with mss.mss() as sct:
                region = {"top": y, "left": x, "width": width, "height": height}
                screenshot = sct.grab(region)
                img = Image.frombytes("RGB", screenshot.size, screenshot.rgb)
        else:
            print("[ERROR] No screen capture library available")
            return None
        
        # Resize if needed
        if max_dim is not None:
            w, h = img.size
            if w > max_dim or h > max_dim:
                ratio = min(max_dim / w, max_dim / h)
                new_size = (int(w * ratio), int(h * ratio))
                img = img.resize(new_size, Image.LANCZOS)
        
        buffer = BytesIO()
        img.save(buffer, format=format)
        return base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    except Exception as e:
        print(f"[ERROR] Region capture to base64 failed: {e}")
        return None


def get_timestamped_path(base_dir="screenshots"):
    """Generate a timestamped screenshot file path."""
    os.makedirs(base_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.join(base_dir, f"screen_{timestamp}.png")
