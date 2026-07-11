"""
LocalRabbit - Modern GUI Application
A professional dark-themed GUI for LocalRabbit AI Agent
Built with CustomTkinter for a modern Windows app experience
"""

import customtkinter as ctk
import threading
import sys
import os
import io
import queue
import time
from datetime import datetime

# Ensure project root is in path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

# ============================================================
# Theme Configuration
# ============================================================
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Color palette
COLORS = {
    "bg_dark": "#0f0f14",
    "bg_card": "#1a1b23",
    "bg_card_hover": "#252630",
    "accent": "#6c5ce7",
    "accent_light": "#a29bfe",
    "primary": "#00cec9",
    "primary_hover": "#55efc4",
    "text": "#f8f9fa",
    "text_dim": "#8b95a2",
    "success": "#00b894",
    "warning": "#fdcb6e",
    "error": "#e17055",
    "border": "#2d2e3a",
    "sidebar_bg": "#12131a",
    "input_bg": "#1e1f2b",
    "button_active": "#6c5ce7",
    "glow": "#6c5ce740",
}

# Modern font configuration
FONTS = {
    "heading": ("Segoe UI", 28, "bold"),
    "subheading": ("Segoe UI", 14),
    "body": ("Segoe UI", 13),
    "button": ("Segoe UI", 14, "bold"),
    "small": ("Segoe UI", 11),
    "mono": ("Cascadia Code", 12),
}


class OutputRedirector:
    """Redirect stdout/stderr to the GUI log panel."""
    
    def __init__(self, text_queue, tag="stdout"):
        self.text_queue = text_queue
        self.tag = tag
        
    def write(self, text):
        if text.strip():
            self.text_queue.put((self.tag, text))
    
    def flush(self):
        pass


class LocalRabbitGUI(ctk.CTk):
    """Main Application Window."""
    
    def __init__(self):
        super().__init__()
        
        # Window configuration
        self.title("LocalRabbit - AI Desktop Agent")
        self.geometry("1100x750")
        self.minsize(900, 600)
        
        # Set window icon if available
        icon_path = os.path.join(PROJECT_ROOT, "assets", "icon.ico")
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)
        
        # State
        self.config = None
        self.ollama_config = None
        self.is_running = False
        self.current_task = None
        self.output_queue = queue.Queue()
        self._recording_session = None
        
        # Load config
        self._load_config()
        
        # Build UI
        self._create_layout()
        
        # Start output polling
        self._poll_output()
        
        # Check Ollama status
        self.after(500, self._check_ollama_status)
    
    def _load_config(self):
        """Load configuration from settings.yaml."""
        try:
            import yaml
            config_path = os.path.join(PROJECT_ROOT, "config", "settings.yaml")
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    self.config = yaml.safe_load(f)
            else:
                self.config = {}
            
            # Configure ollama
            vision_config = self.config.get("vision", {})
            ollama_url = vision_config.get("ollama_url", "http://localhost:11434")
            model = vision_config.get("model", "llava")
            os.environ["OLLAMA_URL"] = ollama_url
            
            self.ollama_config = {
                "model": model,
                "ollama_url": ollama_url,
                "temperature": vision_config.get("temperature", 0.3),
                "max_tokens": vision_config.get("max_tokens", 500),
                "timeout": vision_config.get("timeout", 30)
            }
        except Exception as e:
            self.config = {}
            self.ollama_config = {"model": "llama3.2:latest", "ollama_url": "http://localhost:11434"}
    
    def _create_layout(self):
        """Create the main application layout."""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Left sidebar
        self._create_sidebar()
        
        # Main content area
        self._create_main_area()
    
    def _create_sidebar(self):
        """Create the left sidebar with navigation."""
        sidebar = ctk.CTkFrame(self, width=280, corner_radius=0, 
                              fg_color=COLORS["bg_dark"])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        
        # Logo/Title area
        logo_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=20, pady=(25, 5))
        
        title_label = ctk.CTkLabel(logo_frame, text="LocalRabbit",
                                   font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
                                   text_color=COLORS["primary"])
        title_label.pack(anchor="w")
        
        subtitle = ctk.CTkLabel(logo_frame, text="AI Desktop Agent",
                               font=ctk.CTkFont(size=12),
                               text_color=COLORS["text_dim"])
        subtitle.pack(anchor="w", pady=(2, 0))
        
        # Separator
        sep = ctk.CTkFrame(sidebar, height=1, fg_color=COLORS["border"])
        sep.pack(fill="x", padx=20, pady=15)
        
        # Status indicator
        self.status_frame = ctk.CTkFrame(sidebar, fg_color=COLORS["bg_card"],
                                         corner_radius=10)
        self.status_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        status_inner = ctk.CTkFrame(self.status_frame, fg_color="transparent")
        status_inner.pack(fill="x", padx=15, pady=10)
        
        self.status_dot = ctk.CTkLabel(status_inner, text="*", 
                                       font=ctk.CTkFont(size=14),
                                       text_color=COLORS["warning"])
        self.status_dot.pack(side="left")
        
        self.status_label = ctk.CTkLabel(status_inner, text="Checking Ollama...",
                                        font=ctk.CTkFont(size=12),
                                        text_color=COLORS["text_dim"])
        self.status_label.pack(side="left", padx=(8, 0))
        
        # Mode buttons
        modes_label = ctk.CTkLabel(sidebar, text="MODES",
                                  font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                                  text_color=COLORS["text_dim"])
        modes_label.pack(anchor="w", padx=25, pady=(5, 8))
        
        self.mode_buttons = []
        modes = [
            ("Watch Mode", "DLAM Autonomous Control", self._run_watch_mode),
            ("Build Workflow", "Learn from captured logs", self._run_build_workflow),
            ("Agent Loop", "Autonomous observe-think-act", self._run_agent_loop),
            ("Replay Workflow", "Replay a saved workflow", self._run_replay_workflow),
            ("Planner", "Multi-step task planning", self._run_planner),
            ("Vision Query", "Query vision model", self._run_vision_query),
            ("List Workflows", "View saved workflows", self._run_list_workflows),
            ("Record Everything", "Continuous screen recording", self._run_record_everything),
        ]
        
        for text, desc, command in modes:
            btn_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
            btn_frame.pack(fill="x", padx=12, pady=2)
            
            btn = ctk.CTkButton(btn_frame, text=text, anchor="w",
                               font=ctk.CTkFont(size=13),
                               fg_color="transparent",
                               hover_color=COLORS["bg_card_hover"],
                               text_color=COLORS["text"],
                               height=38, corner_radius=8,
                               command=command)
            btn.pack(fill="x")
            if text == "Record Everything":
                self.record_btn = btn
            self.mode_buttons.append(btn)
        
        # Bottom area - version info
        bottom_frame = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom_frame.pack(side="bottom", fill="x", padx=20, pady=15)
        
        version_label = ctk.CTkLabel(bottom_frame, text="v1.0.0 - Local AI Agent",
                                    font=ctk.CTkFont(size=10),
                                    text_color=COLORS["text_dim"])
        version_label.pack(anchor="w")
    
    def _create_main_area(self):
        """Create the main content area with cards and log panel."""
        main_frame = ctk.CTkFrame(self, fg_color=COLORS["bg_card"], corner_radius=0)
        main_frame.grid(row=0, column=1, sticky="nsew")
        main_frame.grid_columnconfigure(0, weight=1)
        main_frame.grid_rowconfigure(1, weight=1)
        
        # Top bar with mode info and controls
        top_bar = ctk.CTkFrame(main_frame, height=60, fg_color=COLORS["bg_dark"],
                              corner_radius=0)
        top_bar.grid(row=0, column=0, sticky="ew")
        top_bar.grid_propagate(False)
        top_bar.grid_columnconfigure(1, weight=1)
        
        self.mode_title = ctk.CTkLabel(top_bar, text="Welcome to LocalRabbit",
                                      font=ctk.CTkFont(size=18, weight="bold"),
                                      text_color=COLORS["text"])
        self.mode_title.grid(row=0, column=0, padx=20, pady=15, sticky="w")
        
        # Stop button (hidden by default)
        self.stop_btn = ctk.CTkButton(top_bar, text="Stop", width=80,
                                     fg_color=COLORS["error"],
                                     hover_color="#ff6b6b",
                                     command=self._stop_task,
                                     font=ctk.CTkFont(size=12, weight="bold"))
        self.stop_btn.grid(row=0, column=2, padx=20, pady=15, sticky="e")
        self.stop_btn.grid_remove()
        
        # Clear log button
        clear_btn = ctk.CTkButton(top_bar, text="Clear", width=80,
                                 fg_color=COLORS["accent"],
                                 hover_color=COLORS["accent_light"],
                                 command=self._clear_log,
                                 font=ctk.CTkFont(size=12))
        clear_btn.grid(row=0, column=3, padx=(0, 20), pady=15, sticky="e")
        
        # Content area with input panel and log
        content = ctk.CTkFrame(main_frame, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=15, pady=15)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(1, weight=1)
        
        # Input panel (for modes that need input)
        self.input_frame = ctk.CTkFrame(content, fg_color=COLORS["bg_dark"],
                                       corner_radius=12, height=80)
        self.input_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.input_frame.grid_columnconfigure(1, weight=1)
        
        self.input_label = ctk.CTkLabel(self.input_frame, text="Parameter:",
                                       font=ctk.CTkFont(size=12),
                                       text_color=COLORS["text_dim"])
        self.input_label.grid(row=0, column=0, padx=15, pady=12, sticky="w")
        
        self.input_entry = ctk.CTkEntry(self.input_frame, 
                                       placeholder_text="Enter value here...",
                                       font=ctk.CTkFont(size=13),
                                       height=36, corner_radius=8,
                                       fg_color=COLORS["bg_card"],
                                       border_color=COLORS["border"])
        self.input_entry.grid(row=0, column=1, padx=(5, 15), pady=12, sticky="ew")
        
        self.input_btn = ctk.CTkButton(self.input_frame, text="Run",
                                      width=80, height=36,
                                      font=ctk.CTkFont(size=12, weight="bold"),
                                      fg_color=COLORS["primary"],
                                      hover_color=COLORS["primary_hover"],
                                      corner_radius=8)
        self.input_btn.grid(row=0, column=2, padx=(0, 15), pady=12)
        
        # Hide input frame initially
        self.input_frame.grid_remove()
        
        # Log/Output panel
        log_frame = ctk.CTkFrame(content, fg_color=COLORS["bg_dark"],
                                corner_radius=12)
        log_frame.grid(row=1, column=0, sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(1, weight=1)
        
        log_header = ctk.CTkFrame(log_frame, fg_color="transparent", height=35)
        log_header.grid(row=0, column=0, sticky="ew", padx=15, pady=(10, 0))
        
        log_title = ctk.CTkLabel(log_header, text="Output Log",
                                font=ctk.CTkFont(size=13, weight="bold"),
                                text_color=COLORS["text"])
        log_title.pack(side="left")
        
        self.running_indicator = ctk.CTkLabel(log_header, text="Running",
                                            font=ctk.CTkFont(size=11),
                                            text_color=COLORS["success"])
        self.running_indicator.pack(side="right")
        self.running_indicator.pack_forget()
        
        # Log textbox
        self.log_text = ctk.CTkTextbox(log_frame, font=ctk.CTkFont(family="Consolas", size=12),
                                      fg_color=COLORS["bg_card"],
                                      text_color=COLORS["text"],
                                      corner_radius=8,
                                      border_width=1,
                                      border_color=COLORS["border"])
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=15, pady=(8, 15))
        
        # Welcome message
        self._log_message("system", "=" * 50)
        self._log_message("system", "  Welcome to LocalRabbit AI Desktop Agent")
        self._log_message("system", "  Select a mode from the sidebar to begin")
        self._log_message("system", "=" * 50)
        self._log_message("info", f"\n  Model: {self.ollama_config.get('model', 'N/A')}")
        self._log_message("info", f"  URL: {self.ollama_config.get('ollama_url', 'N/A')}")
        self._log_message("system", "")
    
    def _log_message(self, tag, message):
        """Add a message to the log panel."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        prefix = ""
        if tag == "info":
            prefix = f"[{timestamp}] "
        elif tag == "success":
            prefix = f"[{timestamp}] "
        elif tag == "error":
            prefix = f"[{timestamp}] "
        elif tag == "warning":
            prefix = f"[{timestamp}] "
        elif tag == "system":
            prefix = ""
        else:
            prefix = f"[{timestamp}] "
        
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"{prefix}{message}\n")
        self.log_text.configure(state="disabled")
        self.log_text.see("end")
    
    def _clear_log(self):
        """Clear the log panel."""
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
    
    def _poll_output(self):
        """Poll the output queue and display messages."""
        try:
            while True:
                tag, text = self.output_queue.get_nowait()
                for line in text.split('\n'):
                    if line.strip():
                        if tag == "stderr":
                            self._log_message("error", line)
                        else:
                            self._log_message("info", line)
        except queue.Empty:
            pass
        self.after(100, self._poll_output)
    
    def _check_ollama_status(self):
        """Check if Ollama is reachable."""
        def check():
            try:
                import requests
                url = self.ollama_config.get("ollama_url", "http://localhost:11434")
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    self.after(0, lambda: self._update_status(True))
                else:
                    self.after(0, lambda: self._update_status(False))
            except:
                self.after(0, lambda: self._update_status(False))
        
        threading.Thread(target=check, daemon=True).start()
    
    def _update_status(self, connected):
        """Update the Ollama connection status indicator."""
        if connected:
            self.status_dot.configure(text_color=COLORS["success"])
            self.status_label.configure(text="Ollama Connected",
                                       text_color=COLORS["success"])
        else:
            self.status_dot.configure(text_color=COLORS["error"])
            self.status_label.configure(text="Ollama Offline",
                                       text_color=COLORS["error"])
    
    def _set_running(self, running, mode_name=""):
        """Update UI to reflect running state."""
        self.is_running = running
        if running:
            self.mode_title.configure(text=f"Running: {mode_name}")
            self.stop_btn.grid()
            self.running_indicator.pack(side="right")
            for btn in self.mode_buttons:
                btn.configure(state="disabled")
        else:
            self.mode_title.configure(text=mode_name if mode_name else "Ready")
            self.stop_btn.grid_remove()
            self.running_indicator.pack_forget()
            for btn in self.mode_buttons:
                btn.configure(state="normal")
    
    def _stop_task(self):
        """Stop the currently running task."""
        self.is_running = False
        self._log_message("warning", "Stop signal sent. Task will stop at next checkpoint.")
        # Create kill switch file if applicable
        kill_file = os.path.join(PROJECT_ROOT, "STOP_AGENT")
        with open(kill_file, 'w') as f:
            f.write("STOP")
        self._set_running(False, "Stopped")
    
    def _show_input(self, label, placeholder, callback):
        """Show the input panel with given configuration."""
        self.input_frame.grid()
        self.input_label.configure(text=label)
        self.input_entry.configure(placeholder_text=placeholder)
        self.input_entry.delete(0, "end")
        self.input_btn.configure(command=callback)
    
    def _hide_input(self):
        """Hide the input panel."""
        self.input_frame.grid_remove()
    
    def _run_in_thread(self, func, mode_name):
        """Run a function in a background thread."""
        self._set_running(True, mode_name)
        self._log_message("info", f"Starting {mode_name}...")
        
        def wrapper():
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            sys.stdout = OutputRedirector(self.output_queue, "stdout")
            sys.stderr = OutputRedirector(self.output_queue, "stderr")
            try:
                func()
                self.after(0, lambda: self._log_message("success", f"{mode_name} completed."))
            except Exception as e:
                err_msg = str(e)
                self.after(0, lambda msg=err_msg: self._log_message("error", f"Error: {msg}"))
            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr
                self.after(0, lambda: self._set_running(False, "Ready"))
                # Remove kill switch file
                kill_file = os.path.join(PROJECT_ROOT, "STOP_AGENT")
                if os.path.exists(kill_file):
                    os.remove(kill_file)
        
        thread = threading.Thread(target=wrapper, daemon=True)
        thread.start()
    
    # ============================================================
    # Mode Actions
    # ============================================================
    
    def _run_watch_mode(self):
        """Start Watch Mode - DLAM Autonomous Computer Control."""
        from core.watcher import WatchMode
        
        self._watcher = WatchMode()
        self._log_message("info", "[DLAM] Watch Mode ACTIVE - Autonomous Computer Control")
        self._log_message("info", "[DLAM] Type a command below and press Enter to execute.")
        self._log_message("info", "[DLAM] Examples: 'Open Notepad', 'Click the Start menu', 'Type hello world'")
        
        self._show_input("DLAM Command:", "Type what you want the AI to do...",
                        self._execute_watch_command)
    
    def _execute_watch_command(self):
        """Execute a DLAM Watch Mode command."""
        command = self.input_entry.get().strip()
        if not command:
            return
        self.input_entry.delete(0, "end")
        
        self._log_message("info", f"[DLAM] Command: {command}")
        
        def task():
            try:
                self._watcher._execute_command(command)
            except Exception as e:
                print(f"[DLAM] Error: {e}")
        
        self._run_in_thread(task, "DLAM Action")

    def _run_build_workflow(self):
        """Build Workflow from logs."""
        self._show_input("Workflow Name:", "Enter workflow name (or leave empty for auto)", 
                        self._execute_build_workflow)
    
    def _execute_build_workflow(self):
        """Execute the build workflow action."""
        name = self.input_entry.get().strip()
        self._hide_input()
        
        def task():
            from core.learner import build_workflow_from_logs
            log_dir = self.config.get("io", {}).get("logging", {}).get("log_dir", "logs")
            
            if name:
                print(f"[BUILD] Building workflow '{name}' from logs in: {log_dir}")
            else:
                print(f"[BUILD] Building workflow from logs in: {log_dir}")
            
            result = build_workflow_from_logs(log_dir=log_dir, workflow_name=name if name else None)
            if result:
                print(f"[BUILD] Workflow created successfully!")
            else:
                print("[BUILD] No workflow generated (empty logs or error)")
        
        self._run_in_thread(task, "Build Workflow")
    
    def _run_agent_loop(self):
        """Start Agent Loop with a task."""
        self._show_input("Task Description:", "Describe what the agent should do...",
                        self._execute_agent_loop)
    
    def _execute_agent_loop(self):
        """Execute the agent loop."""
        task_desc = self.input_entry.get().strip()
        if not task_desc:
            self._log_message("warning", "Please enter a task description.")
            return
        self._hide_input()
        
        def task():
            from core.agent_loop import AgentLoop
            print(f"[AGENT] Task: {task_desc}")
            print(f"[AGENT] Model: {self.ollama_config['model']}")
            print(f"[AGENT] Starting autonomous agent loop...")
            
            agent = AgentLoop(config=self.config, ollama_config=self.ollama_config)
            agent.run(task_desc)
        
        self._run_in_thread(task, "Agent Loop")
    
    def _run_replay_workflow(self):
        """Replay a saved workflow."""
        self._show_input("Workflow Name:", "Enter workflow name to replay...",
                        self._execute_replay_workflow)
    
    def _execute_replay_workflow(self):
        """Execute workflow replay."""
        name = self.input_entry.get().strip()
        if not name:
            self._log_message("warning", "Please enter a workflow name.")
            return
        self._hide_input()
        
        def task():
            from core.workflows import replay_workflow
            delay = self.config.get("workflows", {}).get("default_delay", 1.0)
            print(f"[REPLAY] Starting workflow: {name}")
            print(f"[REPLAY] Step delay: {delay}s")
            replay_workflow(name, delay=delay)
            print(f"[REPLAY] Workflow '{name}' completed.")
        
        self._run_in_thread(task, "Replay Workflow")
    
    def _run_planner(self):
        """Run the task planner."""
        self._show_input("Task to Plan:", "Describe the task to plan and execute...",
                        self._execute_planner)
    
    def _execute_planner(self):
        """Execute the planner."""
        task_desc = self.input_entry.get().strip()
        if not task_desc:
            self._log_message("warning", "Please enter a task description.")
            return
        self._hide_input()
        
        def task():
            from core.planner import Planner
            print(f"[PLANNER] Task: {task_desc}")
            print(f"[PLANNER] Creating execution plan...")
            
            planner = Planner(config=self.config, ollama_config=self.ollama_config)
            planner.plan_and_execute(task_desc)
        
        self._run_in_thread(task, "Planner")
    
    def _run_vision_query(self):
        """Query the vision model."""
        self._show_input("Question:", "What would you like to know about the screen?",
                        self._execute_vision_query)
    
    def _execute_vision_query(self):
        """Execute vision query."""
        prompt = self.input_entry.get().strip()
        if not prompt:
            prompt = "Describe what you see on this screen in detail."
        self._hide_input()
        
        def task():
            import tempfile
            from PIL import ImageGrab
            
            print(f"[VISION] Capturing screen...")
            screenshot = ImageGrab.grab()
            
            temp_path = os.path.join(tempfile.gettempdir(), "localrabbit_vision.png")
            screenshot.save(temp_path)
            print(f"[VISION] Screenshot saved to temp file")
            print(f"[VISION] Querying {self.ollama_config['model']}...")
            
            from core.vision import query_vision_model, parse_vision_response
            response = query_vision_model(prompt, temp_path, 
                                         model=self.ollama_config["model"])
            if response:
                print(f"\n[VISION] Response:\n")
                print(response)
            else:
                print("[VISION] No response received from vision model.")
        
        self._run_in_thread(task, "Vision Query")
    
    def _run_list_workflows(self):
        """List all saved workflows."""
        self._hide_input()
        
        def task():
            workflow_dir = self.config.get("workflows", {}).get("directory", "config/workflows")
            full_path = os.path.join(PROJECT_ROOT, workflow_dir)
            
            print("=" * 50)
            print("  WORKFLOWS - Saved Workflow List")
            print("=" * 50)
            
            if not os.path.exists(full_path):
                print(f"\n  No workflows directory found at: {workflow_dir}")
                print("  Run Watch Mode + Build Workflow to create workflows.")
                return
            
            import json
            workflows = []
            for f in os.listdir(full_path):
                if f.endswith('.json'):
                    try:
                        fp = os.path.join(full_path, f)
                        with open(fp, 'r') as file:
                            data = json.load(file)
                        name = data.get("name", f.replace('.json', ''))
                        steps = len(data.get("steps", []))
                        workflows.append((name, steps, f))
                    except:
                        workflows.append((f.replace('.json', ''), 0, f))
            
            if workflows:
                print(f"\n  Found {len(workflows)} workflow(s):\n")
                for i, (name, steps, filename) in enumerate(workflows, 1):
                    print(f"  {i}. {name} ({steps} steps) - {filename}")
            else:
                print("\n  No workflows found.")
                print("  Use Watch Mode + Build Workflow to create some.")
            
            print("\n" + "=" * 50)
        
        self._run_in_thread(task, "List Workflows")


    def _run_record_everything(self):
        """Start or stop continuous screen recording."""
        if self._recording_session is not None:
            # Stop recording
            self._log_message("INFO", "Stopping Record Everything mode...")
            try:
                self._recording_session.stop()
                self._log_message("SUCCESS", "Recording stopped. Session saved.")
            except Exception as e:
                self._log_message("ERROR", f"Error stopping recording: {e}")
            self._recording_session = None
            self.record_btn.configure(text="Record Everything")
            return

        # Start recording
        self._log_message("INFO", "Starting Record Everything mode...")
        self.record_btn.configure(text="Stop Recording")

        def task():
            from core.screen_recorder import RecordingSession, start_recording
            session = start_recording()
            self._recording_session = session
            self._log_message("SUCCESS", "Recording started. Click 'Stop Recording' to end.")

        self._run_in_thread(task, "Record Everything")

def main():
    """Main entry point for the GUI application."""
    app = LocalRabbitGUI()
    app.mainloop()


if __name__ == "__main__":
    main()
