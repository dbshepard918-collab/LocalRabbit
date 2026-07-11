#!/usr/bin/env python3
"""
run_localrabbit.py - LocalRabbit Unified Activation Script

A comprehensive CLI/menu interface that orchestrates all LocalRabbit components:
  - Watch Mode (core/watcher.py): Screen capture + event logging
  - Learner (core/learner.py): Build workflows from captured logs
  - Agent Loop (core/agent_loop.py): Autonomous observe-think-act loop
  - Vision (core/vision.py): Ollama llava integration for screen understanding
  - Planner (core/planner.py): Multi-step task planning and execution
  - Workflows (core/workflows.py): Record, replay, and manage workflows

Usage:
    python run_localrabbit.py              # Interactive menu
    python run_localrabbit.py watch        # Start Watch Mode
    python run_localrabbit.py learn <name> # Build workflow from logs
    python run_localrabbit.py agent <task> # Run agent loop
    python run_localrabbit.py replay <name># Replay a workflow
    python run_localrabbit.py plan <task>  # Plan and execute a task
    python run_localrabbit.py list         # List saved workflows
    python run_localrabbit.py vision <img> # Query vision model on an image
"""

import sys
import os
import yaml

# Ensure project root is in path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)


# ============================================================
# Configuration Loader
# ============================================================

def load_config():
    """Load settings from config/settings.yaml"""
    config_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
    if not os.path.exists(config_path):
        print(f"[WARNING] Config file not found: {config_path}")
        print("[WARNING] Using default settings.")
        return {
            "vision": {
                "model": "llava",
                "ollama_url": "http://localhost:11434",
                "temperature": 0.3,
                "max_tokens": 500,
                "timeout": 30
            },
            "safety": {
                "enabled": True,
                "max_clicks_per_minute": 30,
                "kill_switch_file": "STOP_AGENT"
            },
            "workflows": {
                "directory": "config/workflows",
                "default_delay": 1.0
            },
            "io": {
                "logging": {
                    "enabled": True,
                    "log_dir": "logs"
                }
            }
        }
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def configure_ollama(config):
    """Configure Ollama environment from settings."""
    vision_config = config.get("vision", {})
    ollama_url = vision_config.get("ollama_url", "http://localhost:11434")
    model = vision_config.get("model", "llava")

    # Set environment variable for Ollama URL (used by core.vision)
    os.environ["OLLAMA_URL"] = ollama_url

    return {
        "model": model,
        "ollama_url": ollama_url,
        "temperature": vision_config.get("temperature", 0.3),
        "max_tokens": vision_config.get("max_tokens", 500),
        "timeout": vision_config.get("timeout", 30)
    }


def check_ollama_connection(ollama_url):
    """Check if Ollama is reachable."""
    try:
        import requests
        response = requests.get(ollama_url, timeout=5)
        return response.status_code == 200
    except Exception:
        return False


# ============================================================
# Menu Actions
# ============================================================

def action_watch_mode(config):
    """Start Watch Mode - screen capture + event logging."""
    print("\n" + "=" * 60)
    print("  WATCH MODE - Screen Capture & Event Logging")
    print("=" * 60)
    print("\nWatch Mode will capture screen activity and log all")
    print("mouse clicks and keyboard events for later workflow building.")
    print("Press Ctrl+C to stop watching.\n")

    try:
        from core.watcher import watch_mode
        watch_mode()
    except KeyboardInterrupt:
        print("\n[WATCH] Watch Mode stopped by user.")
    except ImportError as e:
        print(f"[ERROR] Could not import watcher module: {e}")
    except Exception as e:
        print(f"[ERROR] Watch Mode error: {e}")


def action_build_workflow(config):
    """Build a workflow from captured event logs via the Learner."""
    print("\n" + "=" * 60)
    print("  LEARNER - Build Workflow from Captured Logs")
    print("=" * 60)

    log_dir = config.get("io", {}).get("logging", {}).get("log_dir", "logs")
    default_log = os.path.join(log_dir, "events", "events.log")

    name = input("\nWorkflow name: ").strip()
    if not name:
        print("[ERROR] Workflow name cannot be empty.")
        return

    log_path = input(f"Log file path [{default_log}]: ").strip()
    if not log_path:
        log_path = default_log

    if not os.path.exists(log_path):
        print(f"[ERROR] Log file not found: {log_path}")
        print("[TIP] Run Watch Mode first to capture events.")
        return

    try:
        from core.learner import build_workflow_from_log
        result = build_workflow_from_log(name, log_path)
        if result:
            print(f"\n[SUCCESS] Workflow '{name}' built successfully!")
        else:
            print(f"\n[INFO] Workflow building completed for '{name}'.")
    except ImportError as e:
        print(f"[ERROR] Could not import learner module: {e}")
    except Exception as e:
        print(f"[ERROR] Learner error: {e}")


def action_agent_loop(config, ollama_config):
    """Run the autonomous observe-think-act agent loop with Ollama vision."""
    print("\n" + "=" * 60)
    print("  AGENT LOOP - Autonomous Observe-Think-Act")
    print("=" * 60)
    print(f"\n  Ollama Model: {ollama_config['model']}")
    print(f"  Ollama URL:   {ollama_config['ollama_url']}")
    print()

    task = input("Enter task for the agent: ").strip()
    if not task:
        print("[ERROR] Task cannot be empty.")
        return

    max_iter_str = input("Max iterations [30]: ").strip()
    max_iterations = int(max_iter_str) if max_iter_str.isdigit() else 30

    delay_str = input("Delay between actions (seconds) [2.0]: ").strip()
    try:
        delay = float(delay_str) if delay_str else 2.0
    except ValueError:
        delay = 2.0

    print(f"\n[AGENT] Starting agent loop...")
    print(f"[AGENT] Task: {task}")
    print(f"[AGENT] Model: {ollama_config['model']}, Max iterations: {max_iterations}, Delay: {delay}s")
    print("[AGENT] Press Ctrl+C to stop.\n")

    try:
        from core.agent_loop import run_agent
        result = run_agent(
            task=task,
            model=ollama_config["model"],
            max_iterations=max_iterations,
            delay=delay,
            verbose=True
        )
        print(f"\n[AGENT] Agent loop finished.")
        if result:
            print(f"[AGENT] Result: {result}")
    except KeyboardInterrupt:
        print("\n[AGENT] Agent loop stopped by user.")
    except ImportError as e:
        print(f"[ERROR] Could not import agent_loop module: {e}")
    except Exception as e:
        print(f"[ERROR] Agent loop error: {e}")


def action_replay_workflow(config):
    """Replay a saved workflow."""
    print("\n" + "=" * 60)
    print("  REPLAY - Execute a Saved Workflow")
    print("=" * 60)

    # List available workflows
    try:
        from core.workflows import list_workflows, replay_workflow
        workflows = list_workflows()

        if not workflows:
            print("\n[INFO] No saved workflows found.")
            print("[TIP] Use Watch Mode + Learner to create workflows, or record one.")
            return

        print("\nAvailable workflows:")
        print("-" * 50)
        for i, wf in enumerate(workflows, 1):
            print(f"  {i}. {wf['name']:20s} | {wf['steps']:3d} steps | {wf.get('created', 'N/A')}")
        print("-" * 50)

        choice = input("\nEnter workflow name or number: ").strip()
        if not choice:
            return

        # Allow selection by number
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(workflows):
                workflow_name = workflows[idx]["name"]
            else:
                print("[ERROR] Invalid selection.")
                return
        else:
            workflow_name = choice

        delay_config = config.get("workflows", {}).get("default_delay", 1.0)
        delay_str = input(f"Delay between steps (seconds) [{delay_config}]: ").strip()
        try:
            delay = float(delay_str) if delay_str else delay_config
        except ValueError:
            delay = delay_config

        print(f"\n[REPLAY] Starting workflow: {workflow_name}")
        replay_workflow(workflow_name, delay=delay)
        print(f"[REPLAY] Workflow '{workflow_name}' completed.")

    except ImportError as e:
        print(f"[ERROR] Could not import workflows module: {e}")
    except Exception as e:
        print(f"[ERROR] Replay error: {e}")


def action_planner(config, ollama_config):
    """Use the planner for multi-step task execution."""
    print("\n" + "=" * 60)
    print("  PLANNER - Intelligent Task Planning & Execution")
    print("=" * 60)
    print(f"\n  Ollama Model: {ollama_config['model']}")
    print(f"  Ollama URL:   {ollama_config['ollama_url']}")
    print()

    task = input("Enter task to plan and execute: ").strip()
    if not task:
        print("[ERROR] Task cannot be empty.")
        return

    max_iter_str = input("Max iterations [10]: ").strip()
    max_iterations = int(max_iter_str) if max_iter_str.isdigit() else 10

    print(f"\n[PLANNER] Planning task: {task}")
    print(f"[PLANNER] Model: {ollama_config['model']}, Max iterations: {max_iterations}")
    print("[PLANNER] Press Ctrl+C to stop.\n")

    try:
        from core.planner import adaptive_execute
        result = adaptive_execute(
            task=task,
            model=ollama_config["model"],
            max_iterations=max_iterations
        )
        if result:
            print(f"\n[PLANNER] Task completed successfully!")
        else:
            print(f"\n[PLANNER] Task execution finished (may not have completed).")
    except KeyboardInterrupt:
        print("\n[PLANNER] Planner stopped by user.")
    except ImportError as e:
        print(f"[ERROR] Could not import planner module: {e}")
    except Exception as e:
        print(f"[ERROR] Planner error: {e}")


def action_vision_query(config, ollama_config):
    """Query the Ollama vision model on a screenshot or image."""
    print("\n" + "=" * 60)
    print("  VISION - Query Ollama Vision Model")
    print("=" * 60)
    print(f"\n  Model: {ollama_config['model']}")
    print(f"  URL:   {ollama_config['ollama_url']}")
    print()

    # Option to capture current screen or use existing image
    print("  1. Capture current screen and analyze")
    print("  2. Analyze an existing image file")
    choice = input("\nChoice [1]: ").strip()

    if choice == "2":
        image_path = input("Image path: ").strip()
        if not os.path.exists(image_path):
            print(f"[ERROR] Image not found: {image_path}")
            return
    else:
        try:
            from utils.screen import capture_screen
            image_path = capture_screen("screenshots/vision_query.png")
            if not image_path:
                print("[ERROR] Failed to capture screen.")
                return
            print(f"[VISION] Screen captured: {image_path}")
        except ImportError as e:
            print(f"[ERROR] Could not import screen utils: {e}")
            return
        except Exception as e:
            print(f"[ERROR] Screen capture error: {e}")
            return

    prompt = input("What would you like to know about the image? ").strip()
    if not prompt:
        prompt = "Describe what you see on this screen in detail."

    print(f"\n[VISION] Querying {ollama_config['model']}...")

    try:
        from core.vision import query_vision_model, parse_vision_response
        response = query_vision_model(prompt, image_path, model=ollama_config["model"])
        if response:
            print(f"\n[VISION] Response:\n")
            print(response)
        else:
            print("[VISION] No response received from vision model.")
    except ImportError as e:
        print(f"[ERROR] Could not import vision module: {e}")
    except Exception as e:
        print(f"[ERROR] Vision query error: {e}")


def action_list_workflows(config):
    """List all available workflows."""
    print("\n" + "=" * 60)
    print("  WORKFLOWS - Saved Workflow List")
    print("=" * 60)

    try:
        from core.workflows import list_workflows
        workflows = list_workflows()

        if not workflows:
            print("\n  No saved workflows found.")
            print("  Use Watch Mode + Learner to create workflows.")
            return

        print(f"\n  Found {len(workflows)} workflow(s):\n")
        print(f"  {'#':<4} {'Name':<25} {'Steps':<8} {'Created'}")
        print(f"  {'-'*4} {'-'*25} {'-'*8} {'-'*20}")
        for i, wf in enumerate(workflows, 1):
            print(f"  {i:<4} {wf['name']:<25} {wf['steps']:<8} {wf.get('created', 'N/A')}")
    except ImportError as e:
        print(f"[ERROR] Could not import workflows module: {e}")
    except Exception as e:
        print(f"[ERROR] Error listing workflows: {e}")


# ============================================================
# Interactive Menu
# ============================================================

BANNER = """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║     🐇  LocalRabbit - Unified Activation Script  🐇         ║
║                                                              ║
║     A Local Autonomous Desktop Agent                         ║
║     Powered by Ollama Vision (llava)                         ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""

MENU = """
┌──────────────────────────────────────────────────────────────┐
│  MAIN MENU                                                    │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  [1] Watch Mode    - Screen capture & event logging          │
│  [2] Build Workflow- Learn workflow from captured logs        │
│  [3] Agent Loop    - Autonomous observe-think-act loop       │
│  [4] Replay        - Replay a saved workflow                 │
│  [5] Planner       - Plan & execute multi-step tasks         │
│  [6] Vision Query  - Query Ollama vision on screen/image     │
│  [7] List Workflows- Show all saved workflows                │
│                                                              │
│  [S] Status        - Check Ollama & system status            │
│  [Q] Quit          - Exit LocalRabbit                        │
│                                                              │
└──────────────────────────────────────────────────────────────┘
"""


def show_status(config, ollama_config):
    """Show system status."""
    print("\n" + "=" * 60)
    print("  SYSTEM STATUS")
    print("=" * 60)

    # Ollama connection
    ollama_url = ollama_config["ollama_url"]
    connected = check_ollama_connection(ollama_url)
    status = "CONNECTED" if connected else "NOT REACHABLE"
    icon = "✓" if connected else "✗"
    print(f"\n  Ollama Server:  {icon} {status} ({ollama_url})")
    print(f"  Vision Model:   {ollama_config['model']}")
    print(f"  Temperature:    {ollama_config['temperature']}")
    print(f"  Max Tokens:     {ollama_config['max_tokens']}")

    # Safety
    safety = config.get("safety", {})
    print(f"\n  Safety Enabled: {'Yes' if safety.get('enabled', True) else 'No'}")
    print(f"  Kill Switch:    {safety.get('kill_switch_file', 'STOP_AGENT')}")

    # Workflows
    try:
        from core.workflows import list_workflows
        workflows = list_workflows()
        print(f"\n  Saved Workflows: {len(workflows)}")
    except Exception:
        print(f"\n  Saved Workflows: (unable to check)")

    # Logs
    log_dir = config.get("io", {}).get("logging", {}).get("log_dir", "logs")
    log_path = os.path.join(log_dir, "events", "events.log")
    if os.path.exists(log_path):
        size = os.path.getsize(log_path)
        print(f"  Event Log:       {log_path} ({size} bytes)")
    else:
        print(f"  Event Log:       No events captured yet")

    print()


def run_interactive(config, ollama_config):
    """Run the interactive menu loop."""
    print(BANNER)

    # Show connection status on startup
    ollama_url = ollama_config["ollama_url"]
    connected = check_ollama_connection(ollama_url)
    if connected:
        print(f"  [OK] Ollama connected at {ollama_url}")
        print(f"  [OK] Using model: {ollama_config['model']}")
    else:
        print(f"  [!!] Ollama not reachable at {ollama_url}")
        print(f"  [!!] Make sure Ollama is running: 'ollama serve'")
    print()

    while True:
        print(MENU)
        try:
            choice = input("  Select option: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  Goodbye! 🐇")
            break

        if choice in ["1", "watch"]:
            action_watch_mode(config)
        elif choice in ["2", "learn", "build"]:
            action_build_workflow(config)
        elif choice in ["3", "agent"]:
            action_agent_loop(config, ollama_config)
        elif choice in ["4", "replay"]:
            action_replay_workflow(config)
        elif choice in ["5", "plan", "planner"]:
            action_planner(config, ollama_config)
        elif choice in ["6", "vision"]:
            action_vision_query(config, ollama_config)
        elif choice in ["7", "list"]:
            action_list_workflows(config)
        elif choice in ["s", "status"]:
            show_status(config, ollama_config)
        elif choice in ["q", "quit", "exit"]:
            print("\n  Goodbye! 🐇\n")
            break
        else:
            print(f"\n  [!] Unknown option: '{choice}'. Please try again.")


# ============================================================
# CLI Mode
# ============================================================

def run_cli(args, config, ollama_config):
    """Handle command-line arguments."""
    command = args[0].lower()

    if command == "watch":
        action_watch_mode(config)

    elif command in ["learn", "build", "build_workflow"]:
        if len(args) < 2:
            print("[ERROR] Usage: python run_localrabbit.py learn <workflow_name> [log_path]")
            return
        name = args[1]
        log_dir = config.get("io", {}).get("logging", {}).get("log_dir", "logs")
        log_path = args[2] if len(args) > 2 else os.path.join(log_dir, "events", "events.log")
        try:
            from core.learner import build_workflow_from_log
            result = build_workflow_from_log(name, log_path)
            print(f"[SUCCESS] Workflow '{name}' built from {log_path}")
        except Exception as e:
            print(f"[ERROR] {e}")

    elif command == "agent":
        task = " ".join(args[1:]) if len(args) > 1 else None
        if not task:
            print("[ERROR] Usage: python run_localrabbit.py agent <task description>")
            return
        try:
            from core.agent_loop import run_agent
            print(f"[AGENT] Starting with task: {task}")
            run_agent(task=task, model=ollama_config["model"], max_iterations=30, delay=2.0, verbose=True)
        except KeyboardInterrupt:
            print("\n[AGENT] Stopped by user.")
        except Exception as e:
            print(f"[ERROR] {e}")

    elif command == "replay":
        if len(args) < 2:
            print("[ERROR] Usage: python run_localrabbit.py replay <workflow_name>")
            return
        name = args[1]
        delay = float(args[2]) if len(args) > 2 else config.get("workflows", {}).get("default_delay", 1.0)
        try:
            from core.workflows import replay_workflow
            replay_workflow(name, delay=delay)
        except Exception as e:
            print(f"[ERROR] {e}")

    elif command in ["plan", "planner"]:
        task = " ".join(args[1:]) if len(args) > 1 else None
        if not task:
            print("[ERROR] Usage: python run_localrabbit.py plan <task description>")
            return
        try:
            from core.planner import adaptive_execute
            print(f"[PLANNER] Planning: {task}")
            adaptive_execute(task=task, model=ollama_config["model"], max_iterations=10)
        except KeyboardInterrupt:
            print("\n[PLANNER] Stopped by user.")
        except Exception as e:
            print(f"[ERROR] {e}")

    elif command == "list":
        action_list_workflows(config)

    elif command == "vision":
        if len(args) < 2:
            print("[ERROR] Usage: python run_localrabbit.py vision <image_path> [prompt]")
            return
        image_path = args[1]
        prompt = " ".join(args[2:]) if len(args) > 2 else "Describe what you see in this image."
        try:
            from core.vision import query_vision_model
            response = query_vision_model(prompt, image_path, model=ollama_config["model"])
            print(f"\n[VISION] Response:\n{response}")
        except Exception as e:
            print(f"[ERROR] {e}")

    elif command == "status":
        show_status(config, ollama_config)

    else:
        print(f"[ERROR] Unknown command: {command}")
        print("\nAvailable commands: watch, learn, agent, replay, plan, list, vision, status")


# ============================================================
# Entry Point
# ============================================================

def main():
    """Main entry point for LocalRabbit unified activation script."""
    # Load configuration
    config = load_config()

    # Configure Ollama integration
    ollama_config = configure_ollama(config)

    # CLI mode or interactive menu
    if len(sys.argv) > 1:
        run_cli(sys.argv[1:], config, ollama_config)
    else:
        run_interactive(config, ollama_config)


if __name__ == "__main__":
    main()
