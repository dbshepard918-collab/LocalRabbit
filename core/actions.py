"""
core/actions.py - Action executor using pyautogui
"""
import time
try:
    import pyautogui
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.5
except ImportError:
    pyautogui = None

def execute_action(action_dict):
    if pyautogui is None:
        print("[ACTIONS] pyautogui not installed")
        return False
    action = action_dict.get("action", "")
    params = action_dict.get("parameters", {})
    try:
        if action == "click":
            x, y = params.get("x", 0), params.get("y", 0)
            pyautogui.click(x, y)
        elif action == "type":
            text = params.get("text", "")
            pyautogui.typewrite(text, interval=0.02) if text.isascii() else pyautogui.write(text)
        elif action == "scroll":
            direction = params.get("direction", "down")
            amount = params.get("amount", 3)
            clicks = -amount if direction == "down" else amount
            pyautogui.scroll(clicks)
        elif action == "hotkey":
            keys = params.get("keys", [])
            if keys:
                pyautogui.hotkey(*keys)
        elif action == "wait":
            time.sleep(params.get("seconds", 1))
        elif action == "drag":
            sx, sy = params.get("start_x", 0), params.get("start_y", 0)
            ex, ey = params.get("end_x", 0), params.get("end_y", 0)
            pyautogui.moveTo(sx, sy)
            pyautogui.drag(ex - sx, ey - sy, duration=0.5)
        elif action == "done":
            return True
        else:
            print(f"[ACTIONS] Unknown action: {action}")
            return False
        return True
    except Exception as e:
        print(f"[ACTIONS] Error executing {action}: {e}")
        return False
