"""
WatchMode - DLAM-like Autonomous Computer Control
Observes the screen, understands natural language commands, and executes
actions like clicking, typing, navigating, and interacting with applications.
Similar to Rabbit R1 Large Action Model (LAM) capabilities.
"""

import os
import sys
import time
import json
import re
import base64
import threading
import subprocess
from io import BytesIO
from datetime import datetime
from core.planner import plan_task_text

try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.5
except ImportError:
    pyautogui = None

try:
    from PIL import ImageGrab, Image
except ImportError:
    ImageGrab = None
    Image = None

try:
    import requests
except ImportError:
    requests = None

try:
    import keyboard as kb_module
except ImportError:
    kb_module = None


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Simple command patterns that don't need vision analysis
SIMPLE_PATTERNS = [
    r"^open\b",
    r"^launch\b",
    r"^start\b",
    r"^close\b",
    r"^type\b",
    r"^press\b",
    r"^click\b.*\bmenu\b",
    r"^run\b",
    r"^search\b",
    r"^find\b",
    r"^navigate\b",
    r"^go to\b",
    r"^switch to\b",
    r"^minimize\b",
    r"^maximize\b",
    r"^scroll\b",
]


def is_simple_command(command):
    """Check if a command matches simple patterns that don't need vision."""
    cmd_lower = command.lower().strip()
    for pattern in SIMPLE_PATTERNS:
        if re.search(pattern, cmd_lower):
            return True
    return False


class TextPlanner:
    """Text-based planner fallback using plan_task_text from core.planner."""

    def plan_from_text(self, command):
        """Use text-based planning to generate action steps."""
        try:
            result = plan_task_text(command)
            if result and isinstance(result, list):
                return result
            elif result and isinstance(result, dict):
                return [result]
            else:
                return []
        except Exception as e:
            print(f"[DLAM] TextPlanner error: {e}")
            return []

SCREENSHOTS_DIR = os.path.join(PROJECT_ROOT, "screenshots")
LOGS_DIR = os.path.join(PROJECT_ROOT, "logs")


class ActionExecutor:
    """Executes computer actions - mouse, keyboard, app launching."""

    def __init__(self):
        if pyautogui is None:
            raise ImportError("pyautogui is required. Install with: pip install pyautogui")
        self.screen_width, self.screen_height = pyautogui.size()

    def click(self, x, y, button="left", clicks=1):
        """Click at screen coordinates."""
        x = max(0, min(x, self.screen_width - 1))
        y = max(0, min(y, self.screen_height - 1))
        pyautogui.click(x, y, clicks=clicks, button=button)
        return f"Clicked {button} at ({x}, {y})"

    def double_click(self, x, y):
        """Double-click at screen coordinates."""
        return self.click(x, y, clicks=2)

    def right_click(self, x, y):
        """Right-click at screen coordinates."""
        return self.click(x, y, button="right")

    def move_mouse(self, x, y):
        """Move mouse to coordinates."""
        pyautogui.moveTo(x, y)
        return f"Moved mouse to ({x}, {y})"

    def drag(self, start_x, start_y, end_x, end_y, duration=0.5):
        """Drag from start to end coordinates."""
        pyautogui.moveTo(start_x, start_y)
        pyautogui.drag(end_x - start_x, end_y - start_y, duration=duration)
        return f"Dragged from ({start_x},{start_y}) to ({end_x},{end_y})"

    def type_text(self, text, interval=0.02):
        """Type text using keyboard."""
        pyautogui.typewrite(text, interval=interval) if text.isascii() else pyautogui.write(text)
        return f"Typed: {text[:50]}..."

    def hotkey(self, *keys):
        """Press a hotkey combination."""
        pyautogui.hotkey(*keys)
        return f"Pressed hotkey: {'+'.join(keys)}"

    def press_key(self, key):
        """Press a single key."""
        pyautogui.press(key)
        return f"Pressed key: {key}"

    def scroll(self, amount, x=None, y=None):
        """Scroll at position. Positive = up, negative = down."""
        if x and y:
            pyautogui.scroll(amount, x, y)
        else:
            pyautogui.scroll(amount)
        direction = "up" if amount > 0 else "down"
        return f"Scrolled {direction} by {abs(amount)}"

    def open_application(self, app_name):
        """Open an application by name."""
        try:
            pyautogui.hotkey("win")
            time.sleep(0.5)
            pyautogui.typewrite(app_name, interval=0.05)
            time.sleep(0.5)
            pyautogui.press("enter")
            return f"Opened application: {app_name}"
        except Exception as e:
            return f"Failed to open {app_name}: {str(e)}"

    def screenshot(self):
        """Capture current screen."""
        if ImageGrab is None:
            raise ImportError("Pillow is required. Install with: pip install Pillow")
        return ImageGrab.grab()

    def get_screen_base64(self):
        """Get screenshot as base64 string for vision model."""
        img = self.screenshot()
        # Resize image for faster vision model processing
        max_dim = 512
        w, h = img.size
        if w > max_dim or h > max_dim:
            ratio = min(max_dim/w, max_dim/h)
            img = img.resize((int(w*ratio), int(h*ratio)))
        buffer = BytesIO()
        img.save(buffer, format="PNG")
        return base64.b64encode(buffer.getvalue()).decode("utf-8")


class VisionAnalyzer:
    """Analyzes screenshots using Ollama vision model."""

    def __init__(self, model="llava", base_url="http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.model_available = self._check_model_available()

    def _check_model_available(self):
        """Check if the vision model is available in Ollama."""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [m.get("name", "") for m in models]
                for name in model_names:
                    if name == self.model or name.startswith(self.model + ":"):
                        return True
                print(f"[DLAM] WARNING: Vision model \'{self.model}\' not found in Ollama.")
                joined = ", ".join(model_names)
                print(f"[DLAM] Available models: {joined}")
                print("[DLAM] Will use text-based planner as fallback for simple commands.")
                return False
            return False
        except Exception:
            print("[DLAM] WARNING: Could not connect to Ollama to check model availability.")
            return False
        if requests is None:
            raise ImportError("requests is required. Install with: pip install requests")

    def analyze_screen(self, image_base64, prompt):
        """Send screenshot to vision model with a prompt."""
        try:
            response = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "images": [image_base64],
                    "stream": False,
                    "options": {"temperature": 0.1}
                },
                timeout=300
            )
            if response.status_code == 200:
                return response.json().get("response", "")
            else:
                return f"Error: API returned status {response.status_code}"
        except Exception as e:
            return f"Vision analysis error: {str(e)}"

    def plan_action(self, image_base64, user_command):
        """Ask the vision model to plan actions for a user command."""
        prompt = f"""You are a computer control AI assistant (like Rabbit R1 DLAM). 
You can see the user's screen. The user wants you to: {user_command}

Analyze the screen and respond with a JSON action plan. Available actions:
- {{"action": "click", "x": <int>, "y": <int>, "description": "<what you're clicking>"}}
- {{"action": "double_click", "x": <int>, "y": <int>, "description": "<what>"}}
- {{"action": "right_click", "x": <int>, "y": <int>, "description": "<what>"}}
- {{"action": "type", "text": "<text to type>", "description": "<why>"}}
- {{"action": "hotkey", "keys": ["key1", "key2"], "description": "<what shortcut>"}}
- {{"action": "press", "key": "<key name>", "description": "<why>"}}
- {{"action": "scroll", "amount": <int>, "description": "<why>"}}
- {{"action": "open_app", "name": "<application name>", "description": "<why>"}}
- {{"action": "wait", "seconds": <float>, "description": "<why waiting>"}}
- {{"action": "done", "description": "<task completed summary>"}}

Respond with ONLY a JSON object with key "steps" containing a list of action steps.
Example: {{"steps": [{{"action": "click", "x": 100, "y": 200, "description": "Click Start menu"}}]}}

Be precise with coordinates based on what you see on screen."""

        result = self.analyze_screen(image_base64, prompt)
        return self._parse_action_plan(result)

    def _parse_action_plan(self, response_text):
        """Parse the action plan from model response."""
        try:
            text = response_text.strip()
            start = text.find("{")
            end = text.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = text[start:end]
                plan = json.loads(json_str)
                if "steps" in plan:
                    return plan["steps"]
                elif "action" in plan:
                    return [plan]
            return [{"action": "done", "description": f"Could not parse plan: {text[:200]}"}]
        except (json.JSONDecodeError, ValueError):
            return [{"action": "done", "description": f"Parse error. Raw: {response_text[:200]}"}]


class WatchMode:
    """
    DLAM-like Watch Mode - Autonomous computer control.
    Observes the screen, understands commands, executes actions.
    """

    def __init__(self):
        self.running = False
        self.executor = ActionExecutor()
        self.analyzer = VisionAnalyzer()
        self.text_planner = TextPlanner()
        self.action_history = []
        self.command_queue = []
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        os.makedirs(SCREENSHOTS_DIR, exist_ok=True)
        os.makedirs(LOGS_DIR, exist_ok=True)

    def start(self):
        """Start Watch Mode - enters command loop."""
        self.running = True
        self._stop_event.clear()
        print("[DLAM] Watch Mode ACTIVE - Autonomous Computer Control")
        print("[DLAM] I can observe your screen and execute actions on command.")
        print("[DLAM] Type commands or say what you want me to do.")
        print("[DLAM] Type 'exit' or 'stop' to end Watch Mode.")
        print("=" * 60)
        self._command_loop()

    def stop(self):
        """Stop Watch Mode."""
        self.running = False
        self._stop_event.set()
        print("[DLAM] Watch Mode stopped.")

    def _command_loop(self):
        """Main command loop - accepts user commands and executes them."""
        while self.running and not self._stop_event.is_set():
            try:
                kill_file = os.path.join(PROJECT_ROOT, "STOP_AGENT")
                if os.path.exists(kill_file):
                    print("[DLAM] Stop signal received.")
                    self.stop()
                    break

                user_input = input("\n[DLAM] Command > ").strip()

                if not user_input:
                    continue
                if user_input.lower() in ("exit", "stop", "quit", "q"):
                    self.stop()
                    break
                if user_input.lower() == "screenshot":
                    self._save_screenshot()
                    continue
                if user_input.lower() == "history":
                    self._show_history()
                    continue
                if user_input.lower() == "help":
                    self._show_help()
                    continue

                self._execute_command(user_input)

            except (KeyboardInterrupt, EOFError):
                print("\n[DLAM] Interrupted.")
                self.stop()
                break
            except Exception as e:
                print(f"[DLAM] Error: {str(e)}")

    def _execute_command(self, command):
        """Execute a user command using text planner or vision + action pipeline."""
        print(f"[DLAM] Processing: {command}")

        # Try text-based planning first for simple commands
        # This avoids the 404 error when llava model is not installed
        if is_simple_command(command) or not self.analyzer.model_available:
            print("[DLAM] Using text-based planner...")
            actions = self.text_planner.plan_from_text(command)
            if actions:
                print(f"[DLAM] Planned {len(actions)} action(s) via text planner:")
                for i, step in enumerate(actions, 1):
                    desc = step.get("description", step.get("action", "unknown"))
                    print(f"  {i}. {desc}")
                print("[DLAM] Executing actions...")
                for i, step in enumerate(actions, 1):
                    if self._stop_event.is_set():
                        print("[DLAM] Execution stopped.")
                        break
                    action = step.get("action", "")
                    result = self._execute_single_action(step)
                    print(f"  [{i}] {action}: {result}")
                    self.action_history.append({
                        "timestamp": datetime.now().isoformat(),
                        "command": command,
                        "action": step,
                        "result": result
                    })
                    time.sleep(0.3)
                print("[DLAM] Command completed.")
                return
            if not self.analyzer.model_available:
                print("[DLAM] Vision model not available and text planner could not handle this.")
                print("[DLAM] Install llava with: ollama pull llava")
                return

        print("[DLAM] Capturing screen...")

        try:
            screen_b64 = self.executor.get_screen_base64()
        except Exception as e:
            print(f"[DLAM] Screen capture failed: {e}")
            return

        print("[DLAM] Analyzing screen and planning actions...")
        action_steps = self.analyzer.plan_action(screen_b64, command)

        if not action_steps:
            print("[DLAM] No actions planned.")
            return

        print(f"[DLAM] Planned {len(action_steps)} action(s):")
        for i, step in enumerate(action_steps, 1):
            desc = step.get("description", step.get("action", "unknown"))
            print(f"  {i}. {desc}")

        print("[DLAM] Executing actions...")
        for i, step in enumerate(action_steps, 1):
            if self._stop_event.is_set():
                print("[DLAM] Execution stopped.")
                break

            action = step.get("action", "")
            result = self._execute_single_action(step)
            print(f"  [{i}] {action}: {result}")

            self.action_history.append({
                "timestamp": datetime.now().isoformat(),
                "command": command,
                "action": step,
                "result": result
            })

            time.sleep(0.3)

        print("[DLAM] Command completed.")

    def _execute_single_action(self, step):
        """Execute a single action step."""
        action = step.get("action", "")

        try:
            if action == "click":
                return self.executor.click(int(step["x"]), int(step["y"]))
            elif action == "double_click":
                return self.executor.double_click(int(step["x"]), int(step["y"]))
            elif action == "right_click":
                return self.executor.right_click(int(step["x"]), int(step["y"]))
            elif action == "type":
                return self.executor.type_text(step.get("text", ""))
            elif action == "hotkey":
                keys = step.get("keys", [])
                return self.executor.hotkey(*keys)
            elif action == "press":
                return self.executor.press_key(step.get("key", ""))
            elif action == "scroll":
                return self.executor.scroll(int(step.get("amount", 3)))
            elif action == "open_app":
                return self.executor.open_application(step.get("name", ""))
            elif action == "wait":
                time.sleep(float(step.get("seconds", 1)))
                return f"Waited {step.get('seconds', 1)}s"
            elif action == "drag":
                return self.executor.drag(
                    int(step["start_x"]), int(step["start_y"]),
                    int(step["end_x"]), int(step["end_y"])
                )
            elif action == "done":
                return step.get("description", "Task completed")
            else:
                return f"Unknown action: {action}"
        except Exception as e:
            return f"Action failed: {str(e)}"

    def _save_screenshot(self):
        """Save a screenshot to disk."""
        try:
            img = self.executor.screenshot()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(SCREENSHOTS_DIR, f"watch_{timestamp}.png")
            img.save(filepath)
            print(f"[DLAM] Screenshot saved: {filepath}")
        except Exception as e:
            print(f"[DLAM] Screenshot error: {e}")

    def _show_history(self):
        """Show action history."""
        if not self.action_history:
            print("[DLAM] No actions in history.")
            return
        print(f"[DLAM] Action History ({len(self.action_history)} actions):")
        for i, entry in enumerate(self.action_history[-10:], 1):
            print(f"  {i}. [{entry['timestamp'][:19]}] {entry['action'].get('action')}: {entry['result'][:60]}")

    def _show_help(self):
        """Show help information."""
        print("""
[DLAM] Watch Mode Help - Autonomous Computer Control
=====================================================
This mode operates like the Rabbit R1 DLAM (Large Action Model).
It observes your screen and executes commands autonomously.

COMMANDS:
  <any natural language>  - Describe what you want done
  screenshot              - Save current screen  
  history                 - Show action history
  help                    - Show this help
  exit/stop/quit          - End Watch Mode

EXAMPLES:
  "Open Notepad and type Hello World"
  "Click the Start menu"
  "Search for weather in the browser"
  "Close the current window"
  "Scroll down on this page"
  "Open File Explorer and navigate to Documents"
  "Take a screenshot and save it"

The AI will:
1. Capture your screen
2. Analyze what it sees using vision AI
3. Plan the necessary actions
4. Execute them (clicks, typing, shortcuts, etc.)
""")


def watch_mode():
    """Entry point for watch mode."""
    watcher = WatchMode()
    watcher.start()


if __name__ == "__main__":
    watch_mode()
