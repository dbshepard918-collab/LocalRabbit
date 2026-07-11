"""
core/agent_loop.py - Main autonomous agent loop
"""
import time
from core.vision import query_vision_model, parse_vision_response, CONTROL_PROMPT
from core.actions import execute_action
from core.safety import is_safe_action, check_kill_switch
from utils.screen import capture_screen, get_timestamped_path
from utils.windows import get_active_window_title

def run_agent(task="Help the user", model="llava", max_iterations=50, delay=2.0, verbose=True):
    print("=" * 60)
    print(f"[AGENT] LocalRabbit Agent Starting")
    print(f"[AGENT] Task: {task}")
    print(f"[AGENT] Press ESC or create STOP_AGENT file to halt")
    print("=" * 60)
    history = []
    iteration = 0
    while iteration < max_iterations:
        iteration += 1
        if check_kill_switch():
            print("[AGENT] Kill switch activated. Stopping.")
            break
        if verbose:
            print(f"\n--- Iteration {iteration}/{max_iterations} ---")
        screenshot_path = get_timestamped_path("screenshots")
        result = capture_screen(screenshot_path)
        if not result:
            time.sleep(delay)
            continue
        active_window = get_active_window_title()
        if verbose:
            print(f"[AGENT] Active window: {active_window}")
        prompt = CONTROL_PROMPT.format(task=task)
        if history:
            recent = history[-3:]
            history_text = "\n".join([f"- {h['action']}: {h.get('thought', '')}" for h in recent])
            prompt += f"\n\nRecent actions:\n{history_text}"
        response = query_vision_model(prompt, screenshot_path, model=model)
        if not response:
            time.sleep(delay)
            continue
        action_dict = parse_vision_response(response)
        if not action_dict:
            time.sleep(delay)
            continue
        thought = action_dict.get("thought", "")
        action = action_dict.get("action", "")
        if verbose:
            print(f"[AGENT] Thought: {thought}")
            print(f"[AGENT] Action: {action}")
        if action == "done":
            print(f"\n[AGENT] Task completed! {thought}")
            history.append({"action": "done", "thought": thought})
            break
        if not is_safe_action(action_dict, active_window):
            print("[AGENT] Action blocked by safety.")
            history.append({"action": action, "thought": thought, "status": "blocked"})
            time.sleep(delay)
            continue
        success = execute_action(action_dict)
        history.append({"action": action, "thought": thought, "status": "success" if success else "failed", "iteration": iteration})
        time.sleep(delay)
    summary = {"task": task, "iterations": iteration, "actions": len(history),
               "completed": any(h.get("action") == "done" for h in history)}
    print(f"\n[AGENT] Done. {summary['actions']} actions, completed={summary['completed']}")
    return summary
