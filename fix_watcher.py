import os, re

WATCHER = os.path.join("core", "watcher.py")
with open(WATCHER, "r", encoding="utf-8") as f:
    content = f.read()

# The old _execute_command starts with this exact text
OLD_START = '''    def _execute_command(self, command):
        """Execute a user command using vision + action pipeline."""
        print(f"[DLAM] Processing: {command}")
        print("[DLAM] Capturing screen...")'''

# New _execute_command with text planner fallback
NEW_START = '''    def _execute_command(self, command):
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

        print("[DLAM] Capturing screen...")'''

if OLD_START in content:
    content = content.replace(OLD_START, NEW_START)
    with open(WATCHER, "w", encoding="utf-8") as f:
        f.write(content)
    print("SUCCESS: _execute_command modified with text planner fallback")
else:
    print("ERROR: Could not find target string in _execute_command")
    print("Searching for method signature...")
    if "def _execute_command" in content:
        print("Method exists but signature differs from expected")
    else:
        print("Method not found at all")
