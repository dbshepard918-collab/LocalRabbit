"""
LocalRabbit - Main Entry Point
A local autonomous Large Action Model inspired by the Rabbit R1.

Usage:
    python main.py                  # Interactive mode
    python main.py agent "task"     # Run agent with a specific task
    python main.py voice            # Voice-controlled agent
    python main.py record name      # Record a new workflow
    python main.py replay name      # Replay a saved workflow
    python main.py list             # List available workflows
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def run_agent_mode(task=None):
    from core.agent_loop import run_agent
    if task is None:
        task = input("[LocalRabbit] Enter task: ").strip()
        if not task:
            return
    print(f"\n[LocalRabbit] Starting agent mode...")
    print(f"[LocalRabbit] Task: {task}")
    return run_agent(task=task, model="llava", max_iterations=30)

def run_voice_agent():
    from core.agent_loop import run_agent
    from io.tts import speak, greet, goodbye
    from io.stt import listen_for_command, get_text_input_fallback
    greet()
    while True:
        task = listen_for_command(timeout=10)
        if not task:
            task = get_text_input_fallback()
        if task.lower() in ["quit", "exit", "stop"]:
            goodbye()
            break
        if task:
            speak(f"Working on: {task}")
            run_agent(task=task, model="llava", max_iterations=20)

def run_interactive():
    print("=" * 60)
    print("  LocalRabbit - Autonomous Desktop Agent")
    print("  Inspired by the Rabbit R1 - Fully Local & Private")
    print("=" * 60)
    print("\nCommands: type a task, 'record <name>', 'replay <name>', 'list', 'quit'\n")
    while True:
        try:
            cmd = input("[LocalRabbit] > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not cmd:
            continue
        if cmd.lower() in ["quit", "exit", "q"]:
            break
        elif cmd.lower() == "list":
            from core.workflows import list_workflows
            for wf in list_workflows():
                print(f"  {wf['name']:20s} | {wf['steps']:3d} steps")
        elif cmd.lower().startswith("record "):
            from core.workflows import record_workflow
            record_workflow(cmd[7:].strip())
        elif cmd.lower().startswith("replay "):
            from core.workflows import replay_workflow
            replay_workflow(cmd[7:].strip())
        else:
            run_agent_mode(task=cmd)

def main():
    if len(sys.argv) < 2:
        run_interactive()
        return
    mode = sys.argv[1].lower()
    if mode == "agent":
        task = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else None
        run_agent_mode(task)
    elif mode in ["voice", "voice_agent"]:
        run_voice_agent()
    elif mode == "record" and len(sys.argv) >= 3:
        from core.workflows import record_workflow
        record_workflow(sys.argv[2])
    elif mode == "replay" and len(sys.argv) >= 3:
        from core.workflows import replay_workflow
        replay_workflow(sys.argv[2])
    elif mode == "watch":
        from core.watcher import watch_mode
        watch_mode()
    elif mode == "build_workflow" and len(sys.argv) >= 3:
        from core.learner import build_workflow_from_log
        build_workflow_from_log(sys.argv[2])
    elif mode == "list":
        from core.workflows import list_workflows
        for wf in list_workflows():
            print(f"  {wf['name']:20s} | {wf['steps']:3d} steps")
    else:
        run_agent_mode(task=" ".join(sys.argv[1:]))

if __name__ == "__main__":
    main()


