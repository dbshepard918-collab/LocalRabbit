"""
core/planner.py - Task planning with smart routing
"""
import json,time,re
from core.vision import query_vision_model,parse_vision_response,query_text_model
from core.ai_provider import query_ai
from core.actions import execute_action
from core.safety import is_safe_action
from utils.windows import get_active_window_title

SIMPLE_TASK_PATTERNS=[r'open\s+\w+',r'launch\s+\w+',r'start\s+\w+',r'close\s+\w+',r'type\s+.+',r'press\s+.+',r'wait\s+\d+',r'run\s+\w+']

APP_LAUNCH_PLANS={
 'word':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Word"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'excel':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Excel"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'notepad':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Notepad"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'chrome':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Chrome"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'firefox':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Firefox"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'calculator':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Calculator"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'powershell':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"PowerShell"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
 'terminal':[{"action":"hotkey","parameters":{"keys":["win"]}},{"action":"wait","parameters":{"seconds":1}},{"action":"type","parameters":{"text":"Terminal"}},{"action":"wait","parameters":{"seconds":1}},{"action":"hotkey","parameters":{"keys":["enter"]}}],
}

def is_simple_task(task):
 task_lower=task.lower().strip()
 for app_name in APP_LAUNCH_PLANS:
  if app_name in task_lower and ('open' in task_lower or 'launch' in task_lower or 'start' in task_lower):return True
 for pattern in SIMPLE_TASK_PATTERNS:
  if re.match(pattern,task_lower):return True
 return False

def get_app_name_from_task(task):
 task_lower=task.lower().strip()
 for app_name in APP_LAUNCH_PLANS:
  if app_name in task_lower:return app_name
 return None

def plan_task_text(task,model="llama3.2:latest"):
 app_name=get_app_name_from_task(task)
 if app_name and app_name in APP_LAUNCH_PLANS:
  print(f"[PLANNER] Using known launch plan for: {app_name}")
  return APP_LAUNCH_PLANS[app_name]
 prompt=f"""You are a Windows desktop automation assistant. Generate a JSON action plan.
Task: {task}
Available actions:
- {{"action":"click","parameters":{{"x":<int>,"y":<int>}}}}
- {{"action":"type","parameters":{{"text":"<string>"}}}}
- {{"action":"hotkey","parameters":{{"keys":["key1","key2"]}}}}
- {{"action":"scroll","parameters":{{"direction":"down"|"up","amount":<int>}}}}
- {{"action":"wait","parameters":{{"seconds":<int>}}}}
- {{"action":"done"}}
For opening apps use Win key then type app name then Enter.
Respond with ONLY a JSON array of actions."""
 response=query_text_model(prompt,model=model)
 if not response:response=query_ai(prompt,provider='ollama',model=model)
 if not response:print("[PLANNER] Text model query failed");return None
 try:
  match=re.search(r'\[.*\]',response,re.DOTALL)
  if match:return json.loads(match.group())
 except json.JSONDecodeError as e:print(f"[PLANNER] JSON parse error: {e}")
 return None

def plan_task(task,image_path,model="llama3.2:latest"):
 prompt=f"""You are a Windows desktop automation assistant. Look at the screenshot and generate a JSON action plan.
Task: {task}
Available actions:
- {{"action":"click","parameters":{{"x":<int>,"y":<int>}}}}
- {{"action":"type","parameters":{{"text":"<string>"}}}}
- {{"action":"hotkey","parameters":{{"keys":["key1","key2"]}}}}
- {{"action":"scroll","parameters":{{"direction":"down"|"up","amount":<int>}}}}
- {{"action":"wait","parameters":{{"seconds":<int>}}}}
- {{"action":"done"}}
Respond with ONLY a JSON array of actions."""
 try:
  response=query_vision_model(prompt,image_path,model='llava')
  if response:
   action_dict=parse_vision_response(response)
   if action_dict:return action_dict
 except Exception as e:print(f"[PLANNER] Vision failed: {e}")
 print("[PLANNER] Falling back to text-only planning")
 return plan_task_text(task,model=model)

def adaptive_execute(task,model="llama3.2:latest",max_iterations=10):
 print(f"[PLANNER] Starting task: {task}")
 if is_simple_task(task):
  print(f"[PLANNER] Simple task detected, using text-only planning")
  actions=plan_task_text(task,model=model)
  if actions:
   print(f"[PLANNER] Executing {len(actions)} planned actions")
   for action_dict in actions:
    if action_dict.get("action")=="done":print("[PLANNER] Task completed!");return True
    active_title=get_active_window_title()
    if is_safe_action(action_dict,active_title):execute_action(action_dict);time.sleep(0.5)
    else:print(f"[PLANNER] Action blocked by safety: {action_dict}")
   return True
 print(f"[PLANNER] Complex task, using vision-based planning")
 try:
  import pyautogui
  screenshot_path="temp_screenshot.png"
 except ImportError:
  print("[PLANNER] pyautogui not available")
  actions=plan_task_text(task,model=model)
  if actions:
   for action_dict in actions:
    if action_dict.get("action")=="done":return True
    execute_action(action_dict);time.sleep(0.5)
   return True
  return False
 for i in range(max_iterations):
  print(f"[PLANNER] Iteration {i+1}/{max_iterations}")
  try:screenshot=pyautogui.screenshot();screenshot.save(screenshot_path)
  except Exception as e:print(f"[PLANNER] Screenshot failed: {e}");continue
  prompt=f"""You are a Windows automation assistant. Look at the screen.
Task: {task}
Iteration: {i+1}
What is the SINGLE next action? Available:
- {{"action":"click","parameters":{{"x":<int>,"y":<int>}}}}
- {{"action":"type","parameters":{{"text":"<string>"}}}}
- {{"action":"hotkey","parameters":{{"keys":["key1","key2"]}}}}
- {{"action":"scroll","parameters":{{"direction":"down"|"up","amount":<int>}}}}
- {{"action":"wait","parameters":{{"seconds":<int>}}}}
- {{"action":"done"}}
If task is complete respond with {{"action":"done"}}.
Respond with ONLY a single JSON action object."""
  response=None
  try:response=query_vision_model(prompt,screenshot_path,model='llava')
  except:pass
  if not response:response=query_text_model(prompt,model=model)
  if not response:response=query_ai(prompt,model=model)
  if not response:print("[PLANNER] All models failed");continue
  action_dict=parse_vision_response(response)
  if not action_dict:continue
  if action_dict.get("action")=="done":print("[PLANNER] Task completed!");return True
  active_title=get_active_window_title()
  if is_safe_action(action_dict,active_title):execute_action(action_dict)
  else:print(f"[PLANNER] Action blocked: {action_dict}")
  time.sleep(1)
 return False


class Planner:
    def __init__(self, config=None, ollama_config=None):
        self.config = config or {}
        self.ollama_config = ollama_config or {}
        self.model = self.ollama_config.get('model', 'llama3.2:latest')
        self.url = self.ollama_config.get('ollama_url', 'http://localhost:11434')
        import os
        os.environ['OLLAMA_URL'] = self.url

    def plan_and_execute(self, task):
        print(f'[PLANNER] Planning task: {task}')
        steps = plan_task_text(task, model=self.model)
        if not steps:
            print('[PLANNER] No plan generated, trying with llama3.2:latest')
            steps = plan_task_text(task, model='llama3.2:latest')
        if not steps:
            print('[PLANNER] Could not generate plan')
            return False
        print(f'[PLANNER] Plan: {len(steps)} steps')
        for i, step in enumerate(steps):
            print(f'[PLANNER] Step {i+1}: {step}')
            execute_action(step)
            time.sleep(0.5)
        print('[PLANNER] Task complete')
        return True
