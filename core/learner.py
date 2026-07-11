"""
core/learner.py - Workflow Builder (Learner) for LocalRabbit

After finishing a task, the learner can:
- Analyze the event timeline from watch mode logs
- Group related actions together
- Identify repeated patterns
- Build a workflow JSON file for later replay

This is how Rabbit R1's DLAM 'Watch & Learn' works - locally.
"""

import json
import os

WORKFLOW_DIR = "config/workflows"
os.makedirs(WORKFLOW_DIR, exist_ok=True)


def build_workflow_from_log(name, log_path="logs/events/events.log"):
    """
    Build a replayable workflow from the event log.
    
    Reads the event log, filters actionable events (clicks, keys, scrolls),
    and saves them as a named workflow JSON file.
    
    Args:
        name: Name for the workflow
        log_path: Path to the event log file
    """
    steps = []
    
    if not os.path.exists(log_path):
        print(f"[LEARNER] No event log found at {log_path}")
        return None
    
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            try:
                evt = json.loads(line.strip())
            except json.JSONDecodeError:
                continue
            
            if evt.get("type") in ("click", "key", "scroll"):
                steps.append({
                    "type": evt["type"],
                    "timestamp": evt.get("timestamp"),
                    "window": evt.get("window", ""),
                    "screenshot": evt.get("screenshot", ""),
                    "x": evt.get("x"),
                    "y": evt.get("y"),
                    "key": evt.get("key"),
                    "amount": evt.get("amount"),
                })
    
    workflow = {
        "name": name,
        "steps": steps,
        "step_count": len(steps),
    }
    
    # Save workflow
    out_path = os.path.join(WORKFLOW_DIR, f"{name}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(workflow, f, indent=2)
    
    print(f"[LEARNER] Workflow '{name}' saved with {len(steps)} steps -> {out_path}")
    return workflow


def list_learned_workflows():
    """List all learned workflows in the workflow directory."""
    workflows = []
    if not os.path.exists(WORKFLOW_DIR):
        return workflows
    
    for fname in os.listdir(WORKFLOW_DIR):
        if fname.endswith(".json"):
            path = os.path.join(WORKFLOW_DIR, fname)
            try:
                with open(path, encoding="utf-8") as f:
                    wf = json.load(f)
                    workflows.append({
                        "name": wf.get("name", fname),
                        "steps": wf.get("step_count", len(wf.get("steps", []))),
                        "path": path,
                    })
            except (json.JSONDecodeError, IOError):
                continue
    
    return workflows
