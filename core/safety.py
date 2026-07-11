"""
core/safety.py - Safety validation system
"""
import os

BLOCKED_WINDOWS = ["Task Manager", "Registry Editor", "PowerShell - Administrator"]
BLOCKED_COMMANDS = ["format", "del /s", "rm -rf", "shutdown", "regedit"]
KILL_SWITCH_FILE = "STOP_AGENT"

def is_safe_action(action_dict, active_window=""):
    for blocked in BLOCKED_WINDOWS:
        if blocked.lower() in active_window.lower():
            print(f"[SAFETY] Blocked: interacting with {active_window}")
            return False
    action = action_dict.get("action", "")
    params = action_dict.get("parameters", {})
    if action == "type":
        text = params.get("text", "").lower()
        for cmd in BLOCKED_COMMANDS:
            if cmd in text:
                print(f"[SAFETY] Blocked dangerous command: {text}")
                return False
    if action == "click":
        x, y = params.get("x", 0), params.get("y", 0)
        if x < 0 or y < 0 or x > 3840 or y > 2160:
            print(f"[SAFETY] Blocked: coordinates out of bounds ({x}, {y})")
            return False
    return True

def check_kill_switch():
    if os.path.exists(KILL_SWITCH_FILE):
        return True
    try:
        import keyboard
        if keyboard.is_pressed("escape"):
            return True
    except:
        pass
    return False
