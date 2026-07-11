"""
io/logging.py - Activity logging module
"""
import os, json, time
from datetime import datetime

class AgentLogger:
    def __init__(self, log_dir="logs", session_name=None):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        if session_name is None:
            session_name = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_name = session_name
        self.session_file = os.path.join(log_dir, f"session_{session_name}.json")
        self.entries = []
        self.start_time = time.time()

    def log(self, event_type, data):
        entry = {"timestamp": datetime.now().isoformat(), "elapsed": round(time.time() - self.start_time, 2), "type": event_type, "data": data}
        self.entries.append(entry)
        if len(self.entries) % 10 == 0:
            self.save()

    def log_action(self, action_dict, success=True):
        self.log("action", {"action": action_dict.get("action", ""), "parameters": action_dict.get("parameters", {}), "success": success})

    def log_error(self, msg, context=""):
        self.log("error", {"message": str(msg), "context": context})

    def save(self):
        data = {"session": self.session_name, "start": datetime.fromtimestamp(self.start_time).isoformat(), "entries": self.entries}
        with open(self.session_file, "w") as f:
            json.dump(data, f, indent=2)

    def get_summary(self):
        actions = [e for e in self.entries if e["type"] == "action"]
        return {"session": self.session_name, "total_actions": len(actions),
                "successful": sum(1 for a in actions if a["data"].get("success")),
                "duration": round(time.time() - self.start_time, 2)}

_global_logger = None
def get_logger():
    global _global_logger
    if _global_logger is None:
        _global_logger = AgentLogger()
    return _global_logger

# Helper function for simple event logging (used by watcher)
_default_logger = None

def log_event(event_type, data=None):
    """Simple event logging function for the watcher."""
    global _default_logger
    if _default_logger is None:
        _default_logger = get_logger()
    action_dict = {"action": event_type, "parameters": data if data else {}}
    _default_logger.log_action(action_dict)
