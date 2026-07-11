"""
Screen Recording and Activity Monitoring Module for LocalRabbit.

This module provides continuous screen capture, vision-based analysis,
and user interaction monitoring capabilities.
"""

import os
import json
import time
import base64
import threading
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Any

import cv2
import numpy as np
import mss
import requests
from pynput import mouse, keyboard

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Default configuration
DEFAULT_CAPTURE_INTERVAL = 2  # seconds
DEFAULT_RECORDINGS_DIR = "recordings"
DEFAULT_ACTIVITY_LOG = "recordings/activity_log.json"
DEFAULT_OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_VISION_MODEL = "llava"
DEFAULT_MAX_IMAGE_SIZE = 512  # pixels


class ActivityLog:
    """Stores timestamped entries of screen descriptions and user interactions."""

    def __init__(self, log_path: str = DEFAULT_ACTIVITY_LOG):
        """
        Initialize the ActivityLog.

        Args:
            log_path: Path to the JSON activity log file.
        """
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._entries: List[Dict[str, Any]] = []
        self._load_existing()

    def _load_existing(self):
        """Load existing log entries from file if it exists."""
        if self.log_path.exists():
            try:
                with open(self.log_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        self._entries = data
                    elif isinstance(data, dict) and 'entries' in data:
                        self._entries = data['entries']
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load existing log: {e}")
                self._entries = []

    def add_entry(self, entry_type: str, description: str, metadata: Optional[Dict] = None):
        """
        Add a timestamped entry to the activity log.

        Args:
            entry_type: Type of entry ('screen_capture', 'mouse_event', 'keyboard_event', 'system').
            description: Human-readable description of the activity.
            metadata: Optional additional metadata dictionary.
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": entry_type,
            "description": description,
            "metadata": metadata or {}
        }

        with self._lock:
            self._entries.append(entry)
            self._save()

    def _save(self):
        """Save current entries to the JSON log file."""
        try:
            with open(self.log_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "session_start": self._entries[0]["timestamp"] if self._entries else None,
                    "last_updated": datetime.now().isoformat(),
                    "total_entries": len(self._entries),
                    "entries": self._entries
                }, f, indent=2, ensure_ascii=False)
        except IOError as e:
            logger.error(f"Failed to save activity log: {e}")

    def get_entries(self, entry_type: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """
        Retrieve log entries, optionally filtered by type.

        Args:
            entry_type: Filter by entry type, or None for all.
            limit: Maximum number of entries to return.

        Returns:
            List of log entry dictionaries.
        """
        with self._lock:
            if entry_type:
                filtered = [e for e in self._entries if e["type"] == entry_type]
            else:
                filtered = self._entries.copy()
            return filtered[-limit:]

    def get_summary(self) -> Dict[str, Any]:
        """Get a summary of the activity log."""
        with self._lock:
            type_counts = {}
            for entry in self._entries:
                t = entry["type"]
                type_counts[t] = type_counts.get(t, 0) + 1
            return {
                "total_entries": len(self._entries),
                "entry_types": type_counts,
                "session_start": self._entries[0]["timestamp"] if self._entries else None,
                "last_entry": self._entries[-1]["timestamp"] if self._entries else None
            }

    def clear(self):
        """Clear all log entries."""
        with self._lock:
            self._entries = []
            self._save()


class InputMonitor:
    """Monitors mouse and keyboard interactions using pynput."""

    def __init__(self, activity_log: ActivityLog):
        """
        Initialize the InputMonitor.

        Args:
            activity_log: ActivityLog instance to record interactions.
        """
        self.activity_log = activity_log
        self._mouse_listener: Optional[mouse.Listener] = None
        self._keyboard_listener: Optional[keyboard.Listener] = None
        self._running = False
        self._lock = threading.Lock()
        self._click_count = 0
        self._key_count = 0
        self._last_mouse_pos = (0, 0)

    def start(self):
        """Start monitoring mouse and keyboard input."""
        with self._lock:
            if self._running:
                return
            self._running = True

        self._mouse_listener = mouse.Listener(
            on_click=self._on_click,
            on_move=self._on_move,
            on_scroll=self._on_scroll
        )
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release
        )

        self._mouse_listener.start()
        self._keyboard_listener.start()
        logger.info("Input monitoring started")

    def stop(self):
        """Stop monitoring mouse and keyboard input."""
        with self._lock:
            if not self._running:
                return
            self._running = False

        if self._mouse_listener:
            self._mouse_listener.stop()
            self._mouse_listener = None
        if self._keyboard_listener:
            self._keyboard_listener.stop()
            self._keyboard_listener = None
        logger.info("Input monitoring stopped")

    def _on_click(self, x, y, button, pressed):
        """Handle mouse click events."""
        if not self._running:
            return False
        if pressed:
            self._click_count += 1
            self.activity_log.add_entry(
                "mouse_event",
                f"Mouse {button.name} clicked at ({x}, {y})",
                {"x": x, "y": y, "button": button.name, "action": "click"}
            )

    def _on_move(self, x, y):
        """Handle mouse move events (sampled to reduce noise)."""
        if not self._running:
            return False
        self._last_mouse_pos = (x, y)

    def _on_scroll(self, x, y, dx, dy):
        """Handle mouse scroll events."""
        if not self._running:
            return False
        direction = "down" if dy < 0 else "up"
        self.activity_log.add_entry(
            "mouse_event",
            f"Mouse scrolled {direction} at ({x}, {y})",
            {"x": x, "y": y, "dx": dx, "dy": dy, "action": "scroll"}
        )

    def _on_key_press(self, key):
        """Handle key press events."""
        if not self._running:
            return False
        self._key_count += 1
        try:
            key_name = key.char if hasattr(key, 'char') and key.char else str(key)
        except AttributeError:
            key_name = str(key)

        # Only log special keys to avoid logging sensitive data
        if hasattr(key, 'name'):
            self.activity_log.add_entry(
                "keyboard_event",
                f"Special key pressed: {key.name}",
                {"key": key.name, "action": "press"}
            )

    def _on_key_release(self, key):
        """Handle key release events."""
        if not self._running:
            return False

    def get_stats(self) -> Dict[str, int]:
        """Get input monitoring statistics."""
        return {
            "total_clicks": self._click_count,
            "total_keystrokes": self._key_count,
            "last_mouse_position": self._last_mouse_pos
        }


class VisionAnalyzer:
    """Analyzes screen captures using the llava vision model via Ollama."""

    def __init__(self, ollama_url: str = DEFAULT_OLLAMA_URL,
                 model: str = DEFAULT_VISION_MODEL,
                 max_image_size: int = DEFAULT_MAX_IMAGE_SIZE):
        """
        Initialize the VisionAnalyzer.

        Args:
            ollama_url: URL of the Ollama API endpoint.
            model: Vision model name to use.
            max_image_size: Maximum image dimension for resizing before analysis.
        """
        self.ollama_url = ollama_url
        self.model = model
        self.max_image_size = max_image_size

    def resize_image(self, image: np.ndarray) -> np.ndarray:
        """
        Resize image to fit within max_image_size while preserving aspect ratio.

        Args:
            image: Input image as numpy array.

        Returns:
            Resized image as numpy array.
        """
        h, w = image.shape[:2]
        if max(h, w) <= self.max_image_size:
            return image

        scale = self.max_image_size / max(h, w)
        new_w = int(w * scale)
        new_h = int(h * scale)
        return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)

    def encode_image_base64(self, image: np.ndarray) -> str:
        """
        Encode an image as base64 string for API transmission.

        Args:
            image: Input image as numpy array (BGR format).

        Returns:
            Base64-encoded string of the JPEG image.
        """
        _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 80])
        return base64.b64encode(buffer).decode('utf-8')

    def analyze_frame(self, image: np.ndarray) -> str:
        """
        Send a frame to the llava model for analysis.

        Args:
            image: Screen capture as numpy array (BGR format).

        Returns:
            Description of what's happening on screen.
        """
        resized = self.resize_image(image)
        img_base64 = self.encode_image_base64(resized)

        payload = {
            "model": self.model,
            "prompt": "Describe what is happening on this computer screen. "
                      "Focus on the active application, any text visible, "
                      "and what the user appears to be doing. Be concise.",
            "images": [img_base64],
            "stream": False
        }

        try:
            response = requests.post(self.ollama_url, json=payload, timeout=60)
            response.raise_for_status()
            result = response.json()
            return result.get("response", "No description available")
        except requests.exceptions.Timeout:
            logger.warning("Vision analysis timed out")
            return "Analysis timed out"
        except requests.exceptions.ConnectionError:
            logger.warning("Could not connect to Ollama API")
            return "Ollama API unavailable"
        except Exception as e:
            logger.error(f"Vision analysis error: {e}")
            return f"Analysis error: {str(e)}"


class ScreenRecorder:
    """
    Continuously captures the screen at configurable intervals.

    Provides start(), stop(), and get_status() methods for controlling recording.
    """

    def __init__(self, capture_interval: float = DEFAULT_CAPTURE_INTERVAL,
                 recordings_dir: str = DEFAULT_RECORDINGS_DIR,
                 enable_vision: bool = True,
                 enable_input_monitoring: bool = True,
                 ollama_url: str = DEFAULT_OLLAMA_URL,
                 vision_model: str = DEFAULT_VISION_MODEL,
                 max_image_size: int = DEFAULT_MAX_IMAGE_SIZE):
        """
        Initialize the ScreenRecorder.

        Args:
            capture_interval: Time in seconds between screen captures.
            recordings_dir: Directory to save screenshots.
            enable_vision: Whether to enable vision model analysis.
            enable_input_monitoring: Whether to monitor mouse/keyboard.
            ollama_url: Ollama API URL.
            vision_model: Vision model name.
            max_image_size: Max image size for vision analysis.
        """
        self.capture_interval = capture_interval
        self.recordings_dir = Path(recordings_dir)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        self.enable_vision = enable_vision
        self.enable_input_monitoring = enable_input_monitoring

        # Components
        self.activity_log = ActivityLog(str(self.recordings_dir / "activity_log.json"))
        self.vision_analyzer = VisionAnalyzer(ollama_url, vision_model, max_image_size)
        self.input_monitor = InputMonitor(self.activity_log)

        # State
        self._running = False
        self._paused = False
        self._capture_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._frame_count = 0
        self._start_time: Optional[float] = None
        self._stop_event = threading.Event()

    def start(self):
        """Start screen recording and monitoring."""
        with self._lock:
            if self._running:
                logger.warning("Screen recorder is already running")
                return
            self._running = True
            self._paused = False
            self._start_time = time.time()
            self._stop_event.clear()

        # Start input monitoring
        if self.enable_input_monitoring:
            self.input_monitor.start()

        # Start capture thread
        self._capture_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._capture_thread.start()

        self.activity_log.add_entry("system", "Screen recording started", {
            "capture_interval": self.capture_interval,
            "vision_enabled": self.enable_vision,
            "input_monitoring": self.enable_input_monitoring
        })
        logger.info("Screen recording started")

    def stop(self):
        """Stop screen recording and monitoring."""
        with self._lock:
            if not self._running:
                logger.warning("Screen recorder is not running")
                return
            self._running = False

        self._stop_event.set()

        # Stop input monitoring
        if self.enable_input_monitoring:
            self.input_monitor.stop()

        # Wait for capture thread to finish
        if self._capture_thread and self._capture_thread.is_alive():
            self._capture_thread.join(timeout=10)

        self.activity_log.add_entry("system", "Screen recording stopped", {
            "total_frames": self._frame_count,
            "duration_seconds": time.time() - self._start_time if self._start_time else 0
        })
        logger.info("Screen recording stopped")

    def pause(self):
        """Pause screen recording without stopping."""
        with self._lock:
            self._paused = True
        self.activity_log.add_entry("system", "Screen recording paused")

    def resume(self):
        """Resume paused screen recording."""
        with self._lock:
            self._paused = False
        self.activity_log.add_entry("system", "Screen recording resumed")

    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the screen recorder.

        Returns:
            Dictionary with recording status information.
        """
        with self._lock:
            elapsed = time.time() - self._start_time if self._start_time and self._running else 0
            return {
                "running": self._running,
                "paused": self._paused,
                "frame_count": self._frame_count,
                "elapsed_seconds": round(elapsed, 2),
                "capture_interval": self.capture_interval,
                "recordings_dir": str(self.recordings_dir),
                "vision_enabled": self.enable_vision,
                "input_monitoring": self.enable_input_monitoring,
                "input_stats": self.input_monitor.get_stats() if self.enable_input_monitoring else None
            }

    def _capture_loop(self):
        """Main capture loop running in a separate thread."""
        with mss.mss() as sct:
            while not self._stop_event.is_set():
                if self._paused:
                    time.sleep(0.5)
                    continue

                try:
                    self._capture_frame(sct)
                except Exception as e:
                    logger.error(f"Capture error: {e}")

                # Wait for the specified interval or until stopped
                self._stop_event.wait(timeout=self.capture_interval)

    def _capture_frame(self, sct: mss.mss):
        """Capture a single frame, save it, and optionally analyze it."""
        # Capture the primary monitor
        monitor = sct.monitors[1]  # Primary monitor
        screenshot = sct.grab(monitor)

        # Convert to numpy array (BGRA -> BGR)
        frame = np.array(screenshot)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"frame_{timestamp}.jpg"
        filepath = self.recordings_dir / filename

        # Save as compressed JPG
        cv2.imwrite(str(filepath), frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        self._frame_count += 1

        # Analyze with vision model if enabled
        description = ""
        if self.enable_vision:
            description = self.vision_analyzer.analyze_frame(frame)

        # Log the capture
        self.activity_log.add_entry("screen_capture", description or "Frame captured", {
            "filename": filename,
            "filepath": str(filepath),
            "frame_number": self._frame_count,
            "resolution": f"{frame.shape[1]}x{frame.shape[0]}"
        })

        logger.debug(f"Captured frame {self._frame_count}: {filename}")


class RecordingSession:
    """
    Manages the full recording lifecycle including setup, execution, and teardown.

    Provides a high-level interface for managing recording sessions with
    configuration, state persistence, and session metadata.
    """

    def __init__(self, session_name: Optional[str] = None,
                 config: Optional[Dict[str, Any]] = None):
        """
        Initialize a RecordingSession.

        Args:
            session_name: Optional name for this session. Auto-generated if not provided.
            config: Optional configuration dictionary overriding defaults.
        """
        self.session_name = session_name or f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.config = config or {}

        # Session directory
        base_dir = self.config.get("recordings_dir", DEFAULT_RECORDINGS_DIR)
        self.session_dir = Path(base_dir) / self.session_name
        self.session_dir.mkdir(parents=True, exist_ok=True)

        # Session metadata
        self.metadata = {
            "session_name": self.session_name,
            "created_at": datetime.now().isoformat(),
            "status": "initialized",
            "config": self.config
        }

        # Create the screen recorder
        self.recorder = ScreenRecorder(
            capture_interval=self.config.get("capture_interval", DEFAULT_CAPTURE_INTERVAL),
            recordings_dir=str(self.session_dir),
            enable_vision=self.config.get("enable_vision", True),
            enable_input_monitoring=self.config.get("enable_input_monitoring", True),
            ollama_url=self.config.get("ollama_url", DEFAULT_OLLAMA_URL),
            vision_model=self.config.get("vision_model", DEFAULT_VISION_MODEL),
            max_image_size=self.config.get("max_image_size", DEFAULT_MAX_IMAGE_SIZE)
        )

        self._save_metadata()

    def start(self):
        """Start the recording session."""
        self.metadata["status"] = "recording"
        self.metadata["started_at"] = datetime.now().isoformat()
        self._save_metadata()
        self.recorder.start()
        logger.info(f"Recording session '{self.session_name}' started")

    def stop(self):
        """Stop the recording session."""
        self.recorder.stop()
        self.metadata["status"] = "completed"
        self.metadata["stopped_at"] = datetime.now().isoformat()
        self.metadata["final_status"] = self.recorder.get_status()
        self._save_metadata()
        logger.info(f"Recording session '{self.session_name}' stopped")

    def pause(self):
        """Pause the recording session."""
        self.recorder.pause()
        self.metadata["status"] = "paused"
        self._save_metadata()

    def resume(self):
        """Resume the recording session."""
        self.recorder.resume()
        self.metadata["status"] = "recording"
        self._save_metadata()

    def get_status(self) -> Dict[str, Any]:
        """Get comprehensive session status."""
        return {
            "session": self.metadata,
            "recorder": self.recorder.get_status(),
            "activity_summary": self.recorder.activity_log.get_summary()
        }

    def get_activity_log(self) -> ActivityLog:
        """Get the activity log for this session."""
        return self.recorder.activity_log

    def _save_metadata(self):
        """Save session metadata to file."""
        metadata_path = self.session_dir / "session_metadata.json"
        try:
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(self.metadata, f, indent=2, ensure_ascii=False)
        except IOError as e:
            logger.error(f"Failed to save session metadata: {e}")


# ============================================================
# GUI Integration - "Record Everything" Mode
# ============================================================

class RecordEverythingMode:
    """
    Integration class that adds a 'Record Everything' mode to the GUI.

    This provides a simple interface for toggling continuous recording
    from a GUI button or command.
    """

    _instance: Optional['RecordEverythingMode'] = None
    _lock = threading.Lock()

    def __new__(cls):
        """Singleton pattern to ensure only one recording mode instance."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        """Initialize RecordEverythingMode (singleton)."""
        if self._initialized:
            return
        self._initialized = True
        self._session: Optional[RecordingSession] = None
        self._active = False

    def toggle(self, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Toggle recording on/off.

        Args:
            config: Optional configuration for the recording session.

        Returns:
            Current status dictionary.
        """
        if self._active:
            return self.stop()
        else:
            return self.start(config)

    def start(self, config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Start 'Record Everything' mode.

        Args:
            config: Optional configuration dictionary.

        Returns:
            Status dictionary.
        """
        if self._active:
            return {"status": "already_recording", "session": self._session.get_status()}

        self._session = RecordingSession(config=config)
        self._session.start()
        self._active = True

        return {
            "status": "recording_started",
            "session_name": self._session.session_name,
            "session_dir": str(self._session.session_dir)
        }

    def stop(self) -> Dict[str, Any]:
        """
        Stop 'Record Everything' mode.

        Returns:
            Final status dictionary.
        """
        if not self._active or not self._session:
            return {"status": "not_recording"}

        self._session.stop()
        result = {
            "status": "recording_stopped",
            "session_name": self._session.session_name,
            "final_status": self._session.get_status()
        }
        self._active = False
        self._session = None
        return result

    def get_status(self) -> Dict[str, Any]:
        """Get current recording mode status."""
        if self._active and self._session:
            return {
                "active": True,
                "session": self._session.get_status()
            }
        return {"active": False}

    @property
    def is_active(self) -> bool:
        """Check if recording is currently active."""
        return self._active


# ============================================================
# Convenience functions for quick usage
# ============================================================

def start_recording(capture_interval: float = DEFAULT_CAPTURE_INTERVAL,
                    enable_vision: bool = True,
                    enable_input_monitoring: bool = True) -> RecordingSession:
    """
    Quick-start a recording session with default settings.

    Args:
        capture_interval: Seconds between captures.
        enable_vision: Enable AI vision analysis.
        enable_input_monitoring: Enable mouse/keyboard monitoring.

    Returns:
        Active RecordingSession instance.
    """
    session = RecordingSession(config={
        "capture_interval": capture_interval,
        "enable_vision": enable_vision,
        "enable_input_monitoring": enable_input_monitoring
    })
    session.start()
    return session


def quick_capture() -> str:
    """
    Take a single screenshot and analyze it.

    Returns:
        Vision model description of the current screen.
    """
    with mss.mss() as sct:
        monitor = sct.monitors[1]
        screenshot = sct.grab(monitor)
        frame = np.array(screenshot)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)

    analyzer = VisionAnalyzer()
    return analyzer.analyze_frame(frame)


# ============================================================
# Main entry point for testing
# ============================================================

if __name__ == "__main__":
    import sys

    print("LocalRabbit Screen Recorder Module")
    print("=" * 40)

    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        # Quick test mode
        print("Running quick capture test...")
        description = quick_capture()
        print(f"Screen description: {description}")
    else:
        # Interactive recording mode
        print("Starting recording session (press Ctrl+C to stop)...")
        session = start_recording(
            capture_interval=2,
            enable_vision=True,
            enable_input_monitoring=True
        )

        try:
            while True:
                time.sleep(5)
                status = session.get_status()
                print(f"  Frames: {status['recorder']['frame_count']} | "
                      f"Elapsed: {status['recorder']['elapsed_seconds']}s")
        except KeyboardInterrupt:
            print("\nStopping recording...")
            session.stop()
            print("Recording session complete.")
            print(f"Files saved to: {session.session_dir}")
