# LocalRabbit

**A Local Autonomous Large Action Model (LAM) inspired by the Rabbit R1**

LocalRabbit is a fully local, privacy-first desktop automation agent that uses vision AI to understand your screen and execute tasks autonomously.

## Features

- Vision-Based Control: Uses Ollama LLaVA model to understand screen content
- Autonomous Agent Loop: Observe-Think-Act cycle for complex tasks
- Multi-Step Planning: Breaks down complex tasks into executable sequences
- Workflow Recording and Replay: Record actions once, replay anytime
- Voice Control: Speech-to-text input with text-to-speech feedback
- Safety System: Built-in guardrails to prevent dangerous actions
- Learning History: Logs all actions for reference and improvement
- Fully Local: All processing on your machine, no data leaves your system

## Architecture

`
localrabbit/
  main.py              - Entry point with all execution modes
  config/
    settings.yaml      - Configuration
    workflows/         - Saved workflow JSON files
  core/
    agent_loop.py      - Main autonomous control loop
    vision.py          - Ollama vision model interface
    actions.py         - PyAutoGUI action executor
    planner.py         - Multi-step task planner
    safety.py          - Safety validation system
    workflows.py       - Workflow record/replay
  io/
    stt.py             - Speech-to-text (Whisper/Vosk)
    tts.py             - Text-to-speech (pyttsx3)
    logging.py         - Activity logging
  utils/
    screen.py          - Screen capture (mss/Pillow)
    windows.py         - Window detection (ctypes)
`

## Requirements

- OS: Windows 10/11
- Python: 3.10+
- Ollama: Running locally with llava model
- Hardware: 8GB+ RAM, GPU recommended

## Installation

1. Install Ollama and pull the LLaVA model:
   ollama pull llava

2. Install Python dependencies:
   pip install pyautogui keyboard mss Pillow pyyaml requests pyttsx3

   Optional for voice: pip install openai-whisper sounddevice numpy scipy

## Usage

Interactive Mode:    python main.py
Agent Mode:         python main.py agent "Open Chrome and search weather"
Voice Mode:         python main.py voice
Record Workflow:    python main.py record my_workflow
Replay Workflow:    python main.py replay my_workflow
List Workflows:     python main.py list

## How It Works

1. Observe: Captures screenshot of current screen
2. Think: Sends screenshot to LLaVA vision model with task context
3. Decide: Model outputs structured action (click, type, scroll, etc.)
4. Validate: Safety system checks action against rules
5. Act: PyAutoGUI executes the validated action
6. Repeat: Loop continues until task complete or max iterations

## Safety Features

- Blocked Windows: Will not interact with Task Manager, Registry Editor
- Coordinate Validation: Ensures clicks within screen bounds
- Dangerous Command Detection: Blocks format, delete, shutdown
- Kill Switch: Press ESC or create STOP_AGENT file to halt
- Rate Limiting: Maximum actions per minute

## License

MIT License - Use freely for personal automation.
