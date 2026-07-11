High-level layout

`text
localrabbit/
  config/
    settings.yaml
    workflows/
      example_workflow.json

  core/
    agent_loop.py
    vision.py
    actions.py
    safety.py
    workflows.py
    learner.py
    watcher.py
    planner.py

  io/
    stt.py
    tts.py
    logging.py

  utils/
    screen.py
    windows.py
    hotkeys.py

  main.py
  README.md
`

---

utils/screen.py

`python
import mss
from PIL import Image
import time
import os

def capturescreen(dirpath="logs/screens"):
    os.makedirs(dirpath, existok=True)
    ts = int(time.time() * 1000)
    path = os.path.join(dir_path, f"{ts}.png")

    with mss.mss() as sct:
        monitor = sct.monitors[1]
        sct_img = sct.grab(monitor)
        img = Image.frombytes("RGB", sctimg.size, sctimg.rgb)
        img.save(path)

    return path, ts
`

---

utils/windows.py

`python
import pygetwindow as gw

def getactivewindow_title():
    win = gw.getActiveWindow()
    return win.title if win else "Unknown"
`

---

utils/hotkeys.py

`python
import keyboard

def killswitchpressed():
    return keyboard.is_pressed("ctrl+shift+q")

def watchtogglepressed():
    return keyboard.is_pressed("ctrl+shift+w")

def confirmactionpressed():
    return keyboard.is_pressed("ctrl+shift+c")
`

---

core/vision.py

`python
import requests
import base64

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llava"

def queryvision(prompt, imagepath):
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

    data = {
        "model": MODEL,
        "prompt": prompt,
        "images": [img_b64],
        "stream": False,
    }
    resp = requests.post(OLLAMA_URL, json=data)
    return resp.json()["response"]
`

---

core/actions.py

`python
import pyautogui

def execute_action(action):
    t = action.get("action")
    if t == "none":
        return
    if t == "click":
        pyautogui.moveTo(action["x"], action["y"], duration=0.2)
        pyautogui.click()
    elif t == "type":
        pyautogui.typewrite(action["text"], interval=0.05)
    elif t == "scroll":
        pyautogui.scroll(action["amount"])
`

---

core/safety.py

`python
SENSITIVE_TITLES = ["Settings", "Control Panel", "Bank", "Password", "Security", "Account"]

def issensitivewindow(title):
    return any(s.lower() in title.lower() for s in SENSITIVE_TITLES)

def issafeaction(action, title):
    if issensitivewindow(title):
        return False
    # add more rules here
    return True
`

---

io/logging.py

`python
import json
import os

LOG_DIR = "logs/events"

os.makedirs(LOGDIR, existok=True)

def log_event(event):
    path = os.path.join(LOG_DIR, "events.log")
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(event) + "\n")
`

---

core/watcher.py

`python
from utils.screen import capture_screen
from utils.windows import getactivewindow_title
from utils.hotkeys import killswitchpressed
from io.logging import log_event
import time

def watch_mode():
    print("Watch Mode ON. Ctrl+Shift+Q to stop.")
    while True:
        if killswitchpressed():
            print("Watch Mode OFF.")
            break

        imgpath, ts = capturescreen()
        title = getactivewindow_title()

        log_event({
            "type": "watch",
            "timestamp": ts,
            "window": title,
            "screenshot": img_path,
        })

        time.sleep(1)
`

---

core/learner.py

`python
import json
import os

WORKFLOW_DIR = "config/workflows"
os.makedirs(WORKFLOWDIR, existok=True)

def buildworkflowfromlog(name, logpath="logs/events/events.log"):
    steps = []
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            evt = json.loads(line)
            if evt["type"] in ("click", "key", "scroll"):
                steps.append(evt)

    wf = {"name": name, "steps": steps}
    out = os.path.join(WORKFLOW_DIR, f"{name}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2)
    return out
`

---

core/workflows.py

`python
import json
import os
from core.actions import execute_action

WORKFLOW_DIR = "config/workflows"

def load_workflow(name):
    path = os.path.join(WORKFLOW_DIR, f"{name}.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def replay_workflow(name):
    wf = load_workflow(name)
    for step in wf["steps"]:
        if step["type"] == "click":
            execute_action({"action": "click", "x": step["x"], "y": step["y"]})
        # extend for type/scroll/etc.
`

---

core/agent_loop.py

`python
import time
import json
from utils.screen import capture_screen
from utils.windows import getactivewindow_title
from utils.hotkeys import killswitchpressed, confirmactionpressed
from core.vision import query_vision
from core.actions import execute_action
from core.safety import issafeaction
from io.logging import log_event

CONTROL_PROMPT = """
You are a Windows control agent.
Given the screenshot, output ONE next action as JSON ONLY:
{"action": "click", "x": 500, "y": 600}
{"action": "type", "text": "hello"}
{"action": "scroll", "amount": -500}
{"action": "none"}
If unsure, use {"action": "none"}.
No explanations, only JSON.
"""

def run_agent():
    print("Agent ON. Ctrl+Shift+Q to stop.")
    while True:
        if killswitchpressed():
            print("Agent OFF.")
            break

        imgpath, ts = capturescreen()
        title = getactivewindow_title()

        resp = queryvision(CONTROLPROMPT, img_path)
        try:
            action = json.loads(resp)
        except Exception:
            continue

        if not issafeaction(action, title):
            continue

        # optional confirm for risky actions
        if action.get("action") in ("click", "type") and not confirmactionpressed():
            continue

        execute_action(action)

        log_event({
            "type": "agent_action",
            "timestamp": ts,
            "window": title,
            "screenshot": img_path,
            "action": action,
        })

        time.sleep(1)
`

---

main.py

`python
from core.agentloop import runagent
from core.watcher import watch_mode
from core.workflows import replay_workflow
from core.learner import buildworkflowfrom_log

if name == "main":
    mode = "agent"  # later: parse from CLI args

    if mode == "agent":
        run_agent()
    elif mode == "watch":
        watch_mode()
    elif mode == "replay":
        replayworkflow("exampleworkflow")
    elif mode == "build_workflow":
        buildworkflowfromlog("exampleworkflow")
`

---

This is a full skeleton you can grow into:

- Always‑watching mode  
- Learning from your behavior  
- Replaying workflows  
- Autonomous agent with safety and local privacy  


