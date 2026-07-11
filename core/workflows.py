"""
core/workflows.py - Workflow recorder and replay
"""
import os, json, time
from datetime import datetime

class Workflow:
    def __init__(self, name, steps=None):
        self.name = name
        self.steps = steps or []
        self.created_at = datetime.now().isoformat()
        self.metadata = {"description": "", "author": "LocalRabbit", "version": "1.0"}

    def add_step(self, step):
        step["timestamp"] = datetime.now().isoformat()
        step["step_number"] = len(self.steps) + 1
        self.steps.append(step)

    def save(self, path=None):
        if path is None:
            path = f"config/workflows/{self.name}.json"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {"name": self.name, "created_at": self.created_at, "metadata": self.metadata, "steps": self.steps}
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        print(f"[INFO] Workflow saved: {path} ({len(self.steps)} steps)")

    @staticmethod
    def load(path):
        with open(path, "r") as f:
            data = json.load(f)
        wf = Workflow(name=data["name"], steps=data.get("steps", []))
        wf.created_at = data.get("created_at", "")
        wf.metadata = data.get("metadata", {})
        return wf

def record_workflow(name):
    print(f"[RECORD] Starting workflow recording: {name}")
    print("[RECORD] Press Ctrl+Shift+S to stop recording")
    workflow = Workflow(name)
    try:
        import keyboard
        while True:
            if keyboard.is_pressed("ctrl+shift+s"):
                break
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    workflow.save()
    return workflow

def replay_workflow(name, delay=1.0):
    from core.actions import execute_action
    from core.safety import is_safe_action
    path = name if os.path.exists(name) else f"config/workflows/{name}.json"
    if not os.path.exists(path):
        print(f"[ERROR] Workflow not found: {path}")
        return False
    workflow = Workflow.load(path)
    print(f"[REPLAY] Starting: {workflow.name} ({len(workflow.steps)} steps)")
    for i, step in enumerate(workflow.steps):
        if not is_safe_action(step, ""):
            continue
        execute_action(step)
        time.sleep(delay)
    return True

def list_workflows(workflows_dir="config/workflows"):
    if not os.path.exists(workflows_dir):
        return []
    workflows = []
    for f in os.listdir(workflows_dir):
        if f.endswith(".json"):
            path = os.path.join(workflows_dir, f)
            try:
                wf = Workflow.load(path)
                workflows.append({"name": wf.name, "steps": len(wf.steps), "created": wf.created_at, "path": path})
            except:
                pass
    return workflows
