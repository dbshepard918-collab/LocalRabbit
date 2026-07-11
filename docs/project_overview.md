
Project overview

You’re building a local autonomous agent that can:

- See your Windows 11 screen  
- Understand what’s on it  
- Control mouse/keyboard  
- Learn and replay workflows  
- Optionally talk (voice in/out)  
- Do all of this without sending data to the cloud

Let’s call it: LocalRabbit.

---

1. Folder structure

`text
localrabbit/
  config/
    settings.yaml
    workflows/
      samsung_reset.json
      example_login.json

  core/
    agent_loop.py
    vision.py
    actions.py
    planner.py
    safety.py
    workflows.py

  io/
    stt.py
    tts.py
    logging.py

  utils/
    screen.py
    windows.py

  main.py
  README.md
`

---

2. Core modules

utils/screen.py
- Responsibility: capture screenshots.
- Uses: mss, Pillow.

`python
def capture_screen(path="screen.png"):
    ...
    return path
`

utils/windows.py
- Responsibility: know what window/app is active.
- Uses: pygetwindow or pyautogui.getActiveWindow().

`python
def getactivewindow_title():
    ...
    return title
`

---

core/vision.py
- Responsibility: talk to Ollama (vision model).
- Input: prompt + screenshot path.
- Output: model response (string, ideally JSON).

`python
def queryvisionmodel(prompt, image_path, model="llava"):
    ...
    return response_str
`

---

core/actions.py
- Responsibility: execute low-level actions.
- Uses: pyautogui, keyboard.

`python
def executeaction(actiondict):
    # click, type, scroll, etc.
`

---

core/safety.py
- Responsibility: guardrails.
- Examples:
  - Kill switch (Ctrl+Shift+Q).
  - Window blacklist (Settings, Control Panel, Password pages).
  - “Dangerous action” filter.

`python
def issafeaction(actiondict, activewindow_title):
    ...
    return True/False
`

---

core/workflows.py
- Responsibility: record and replay workflows.
- Stores JSON files in config/workflows/.

`python
class Workflow:
    def init(self, name, steps=None):
        self.name = name
        self.steps = steps or []

    def add_step(self, step):
        self.steps.append(step)

    def save(self, path):
        ...

    @staticmethod
    def load(path):
        ...
`

- Recorder mode:
  - Hook into pyautogui/keyboard to log your manual actions.
- Replay mode:
  - Use saved steps as a script, optionally adjusted by vision.

---

core/planner.py
- Responsibility: multi-step tasks.
- Example: “Reset Samsung password”:

`python
def runtaskresetsamsung(agentcontext):
    # 1. Open browser / focus tab
    # 2. Navigate (via workflow or model-guided clicks)
    # 3. Fill fields
    # 4. Submit
`

Planner can:

- Call vision.queryvisionmodel for each step.
- Use actions.execute_action to act.
- Use safety.issafeaction before each action.

---

core/agent_loop.py
- Responsibility: main autonomous loop.

`python
def run_agent():
    while True:
        if safety.killswitchpressed():
            break

        imgpath = screen.capturescreen()
        activetitle = windows.getactivewindowtitle()

        response = vision.queryvisionmodel(CONTROLPROMPT, imgpath)
        actiondict = parsejson(response)

        if not safety.issafeaction(actiondict, activetitle):
            continue

        actions.executeaction(actiondict)
`

---

3. Voice and interaction (io/)

io/stt.py
- Local speech-to-text (Whisper, Vosk).
- Converts your voice commands into text tasks.

io/tts.py
- Local text-to-speech.
- Reads back what the agent did or status updates.

io/logging.py
- Logs:
  - Screenshots paths
  - Model outputs
  - Actions executed
  - Errors

This becomes your “learning history.”

---

4. main.py

Entry point with modes:

`python
if name == "main":
    # Modes:
    # 1. agent (autonomous)
    # 2. record_workflow
    # 3. replay_workflow
    # 4. voice_agent

    mode = "agent"  # or from CLI args

    if mode == "agent":
        run_agent()
    elif mode == "record_workflow":
        recordworkflow("samsungreset")
    elif mode == "replay_workflow":
        replayworkflow("samsungreset")
    elif mode == "voice_agent":
        runvoiceagent()
`

---

5. How this gets you “Rabbit R1 but local”

- Autonomy: agent_loop.py + planner.py  
- Screen understanding: vision.py + Ollama vision model  
- Control: actions.py + pyautogui  
- Workflow learning: workflows.py + recorder/replay  
- Voice: stt.py + tts.py  
- Privacy: no cloud calls, all local modules  

You can start small:

1. Get agent_loop + vision + actions working.  
2. Add safety.  
3. Add workflows (record/replay).  
4. Add voice last.

