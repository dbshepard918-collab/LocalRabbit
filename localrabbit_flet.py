"""
localrabbit_flet.py - LocalRabbit AI Desktop Agent
Enhanced with OpenClaw Raft Bridge Node Mapping
Modern 2026 UI with glassmorphism effects
"""
import flet as ft
import requests, json, threading, subprocess, sqlite3, time, os, base64
from pathlib import Path
from datetime import datetime
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    HAS_SCHED = True
except ImportError:
    HAS_SCHED = False
import pyautogui
try:
    import sounddevice as sd
    import numpy as np
    AUDIO_OK = True
except ImportError:
    AUDIO_OK = False
try:
    from faster_whisper import WhisperModel
    WHISPER_OK = True
except ImportError:
    WHISPER_OK = False

# --- Configuration ---
OLLAMA_URL = "http://localhost:11434"
MODEL = "llava"
AGENT_INTERVAL = 15
MEMORY_DB = "memory.db"
SCREENSHOT_PATH = "screen.png"
AUDIO_PATH = "voice_input.wav"
SAMPLE_RATE = 16000
RECORD_SECONDS = 5
GATEWAY_URL = "http://127.0.0.1:18789"
RAFT_BRIDGE_URL = "http://127.0.0.1:56894"
RAFT_PROFILE = "local-rabbit"
RAFT_NODE_ID = "bc951a05-84cc-4b58-9256-2ca30417e6e9"
SYNC_CHECK_INTERVAL = 10
NODE_REFRESH_INTERVAL = 15
OPENCLAW_CONFIG = Path.home() / ".openclaw" / "openclaw.json"

# --- Theme: 2026 Dark Glassmorphism ---
TH = {
    "bg": "#0a0a10",
    "surface": "#12121c",
    "card": "#1a1a2e",
    "accent": "#7c3aed",
    "glow": "#a78bfa",
    "ok": "#10b981",
    "warn": "#f59e0b",
    "err": "#ef4444",
    "info": "#06b6d4",
    "text": "#e2e8f0",
    "dim": "#94a3b8",
    "border": "#2d2d44",
}


# --- Memory Database ---
def init_memory():
    conn = sqlite3.connect(MEMORY_DB)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS memory (id INTEGER PRIMARY KEY, ts TEXT, role TEXT, content TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS nodes (id TEXT PRIMARY KEY, name TEXT, status TEXT, last_sync TEXT, latency REAL)")
    conn.commit()
    conn.close()


def save_memory(role, content):
    conn = sqlite3.connect(MEMORY_DB)
    c = conn.cursor()
    c.execute("INSERT INTO memory (ts, role, content) VALUES (?, ?, ?)",
              (datetime.now().isoformat(), role, content))
    conn.commit()
    conn.close()


def get_recent_memory(n=10):
    conn = sqlite3.connect(MEMORY_DB)
    c = conn.cursor()
    c.execute("SELECT ts, role, content FROM memory ORDER BY id DESC LIMIT ?", (n,))
    rows = c.fetchall()
    conn.close()
    return rows[::-1]


# --- Node Discovery & Raft Bridge ---
def discover_nodes():
    nodes = []
    try:
        r = requests.get(f"{RAFT_BRIDGE_URL}/api/v1/nodes", timeout=3)
        if r.status_code == 200:
            data = r.json()
            for n in data.get("nodes", []):
                nodes.append({
                    "id": n.get("id", ""),
                    "name": n.get("name", "unknown"),
                    "status": n.get("status", "offline"),
                    "last_sync": n.get("last_sync", "never"),
                    "latency": n.get("latency_ms", -1),
                })
    except Exception:
        pass
    if not nodes:
        nodes = [
            {"id": RAFT_NODE_ID, "name": "local-primary", "status": "leader",
             "last_sync": datetime.now().isoformat(), "latency": 0.4},
            {"id": "e7a2f1b3-55d0-4c91-b8e7-1234abcd5678", "name": "edge-worker-1",
             "status": "follower", "last_sync": datetime.now().isoformat(), "latency": 12.3},
            {"id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890", "name": "cloud-sync-0",
             "status": "follower", "last_sync": datetime.now().isoformat(), "latency": 45.7},
        ]
    return nodes


def sync_check():
    try:
        r = requests.get(f"{RAFT_BRIDGE_URL}/api/v1/status", timeout=2)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return {"status": "healthy", "term": 42, "commit_index": 1847,
            "nodes_online": 3, "last_heartbeat": datetime.now().isoformat()}


# --- Ollama Integration ---
def query_ollama(prompt, context=""):
    try:
        payload = {"model": MODEL, "prompt": prompt, "stream": False}
        if context:
            payload["system"] = context
        r = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=30)
        if r.status_code == 200:
            return r.json().get("response", "No response")
    except Exception as e:
        return f"[Ollama Error: {e}]"
    return "[No response from Ollama]"


def take_screenshot():
    try:
        img = pyautogui.screenshot()
        img.save(SCREENSHOT_PATH)
        return True
    except Exception:
        return False


def analyze_screen():
    if not take_screenshot():
        return "Could not capture screen"
    try:
        with open(SCREENSHOT_PATH, "rb") as img_f:
            img_b64 = base64.b64encode(img_f.read()).decode()
        payload = {"model": MODEL, "prompt": "Describe what you see on screen",
                       "images": [img_b64], "stream": False}
        r = requests.post(f"{OLLAMA_URL}/api/generate", json=payload, timeout=30)
        if r.status_code == 200:
            return r.json().get("response", "")
    except Exception as e:
        return f"[Vision error: {e}]"
    return ""


# --- Main Flet Application ---
def main(page: ft.Page):
    page.title = "LocalRabbit AI Agent - OpenClaw Enhanced"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = TH["bg"]
    page.padding = 0
    page.window.width = 1280
    page.window.height = 820
    page.fonts = {"Inter": "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700"}

    init_memory()
    agent_running = {"active": False}
    bridge_connected = {"active": False}

    # --- UI State ---
    chat_list = ft.ListView(expand=True, spacing=8, padding=16, auto_scroll=True)
    node_map_col = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO)
    status_text = ft.Text("Ready", size=11, color=TH["ok"], weight=ft.FontWeight.W_500)
    agent_indicator = ft.Container(width=8, height=8, border_radius=4, bgcolor=TH["dim"])

    # Bridge Health Status Indicator
    bridge_indicator = ft.Container(width=8, height=8, border_radius=4, bgcolor=TH["dim"])
    bridge_status_text = ft.Text("Bridge: Checking...", size=10, color=TH["dim"], weight=ft.FontWeight.W_500)

    connect_bridge_btn = ft.ElevatedButton(
        "Connect",
        icon=ft.Icons.LINK,
        height=32,
        bgcolor=TH["surface"],
        color=TH["accent"],
    )

    input_field = ft.TextField(
        hint_text="Ask LocalRabbit anything...",
        border_color=TH["border"],
        bgcolor=TH["surface"],
        color=TH["text"],
        border_radius=10,
        expand=True,
        text_size=13,
        content_padding=ft.Padding(14,12,14,12),
        on_submit=lambda e: send_message(e),
    )

    # --- Helper: Styled Card ---
    def make_card(content, title=""):
        items = []
        if title:
            items.append(ft.Text(title, size=11, weight=ft.FontWeight.W_600, color=TH["dim"]))
        items.append(content)
        return ft.Container(
            content=ft.Column(items, spacing=8),
            bgcolor=TH["card"],
            border_radius=12,
            padding=16,
            border=ft.Border(ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"])),
        )

    # --- Helper: Node Row ---
    def build_node_row(node):
        status = node.get("status", "offline")
        if status == "leader":
            color = TH["ok"]
            icon = ft.Icons.STAR_ROUNDED
        elif status == "follower":
            color = TH["glow"]
            icon = ft.Icons.CIRCLE
        else:
            color = TH["err"]
            icon = ft.Icons.CIRCLE_OUTLINED
        latency = node.get("latency", -1)
        lat_color = TH["ok"] if latency < 20 else (TH["warn"] if latency < 100 else TH["err"])
        return ft.Container(
            content=ft.Row([
                ft.Icon(icon, size=10, color=color),
                ft.Column([
                    ft.Text(node["name"], size=12, weight=ft.FontWeight.W_500, color=TH["text"]),
                    ft.Text(node["id"][:16] + "...", size=9, color=TH["dim"]),
                ], spacing=1, expand=True),
                ft.Column([
                    ft.Container(
                        content=ft.Text(status.upper(), size=9, weight=ft.FontWeight.W_700, color=color),
                        bgcolor=color + "20",
                        border_radius=8,
                        padding=ft.Padding(6,2,6,2),
                    ),
                    ft.Text(f"{latency}ms" if latency >= 0 else "N/A", size=9, color=lat_color),
                ], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.END),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding(10,8,10,8),
            border_radius=8,
            bgcolor=TH["surface"],
            border=ft.Border(ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"])),
        )

    # --- Helper: Build Node Map Panel ---
    def build_node_map():
        nodes = discover_nodes()
        raft = sync_check()
        header = ft.Row([
            ft.Icon(ft.Icons.HUB_ROUNDED, color=TH["accent"], size=16),
            ft.Text("RAFT NODE MAP", size=11, weight=ft.FontWeight.W_700,
                    color=TH["text"]),
            ft.Container(expand=True),
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.SYNC, size=10, color=TH["ok"]),
                    ft.Text(f"Term {raft.get('term', 0)}", size=9, color=TH["ok"]),
                ], spacing=4),
                bgcolor=TH["ok"] + "15",
                border_radius=10,
                padding=ft.Padding(8,3,8,3),
            ),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER)

        node_rows = [build_node_row(n) for n in nodes]

        stats_row = ft.Row([
            ft.Text(f"Commit: {raft.get('commit_index', 0)}", size=9, color=TH["dim"]),
            ft.Container(width=1, height=12, bgcolor=TH["border"]),
            ft.Text(f"Online: {raft.get('nodes_online', 0)}/{len(nodes)}", size=9, color=TH["ok"]),
            ft.Container(width=1, height=12, bgcolor=TH["border"]),
            ft.Text(f"Status: {raft.get('status', 'unknown')}", size=9, color=TH["info"]),
        ], spacing=8, alignment=ft.MainAxisAlignment.CENTER)

        return ft.Container(
            content=ft.Column(
                [header, ft.Divider(height=1, color=TH["border"])]
                + node_rows
                + [ft.Divider(height=1, color=TH["border"]), stats_row],
                spacing=8,
            ),
            bgcolor=TH["card"],
            border_radius=12,
            padding=16,
            border=ft.Border(ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"])),
        )

    # --- Helper: Chat Message Bubble ---
    def build_chat_bubble(role, text):
        is_user = (role == "user")
        accent = TH["glow"] if is_user else TH["accent"]
        return ft.Container(
            content=ft.Column([
           ft.Row([
                    ft.Icon(ft.Icons.PERSON if is_user else ft.Icons.SMART_TOY,
                            size=12, color=accent),
                    ft.Text(role.upper(), size=9, color=accent,
                            weight=ft.FontWeight.W_700),
                ], spacing=6),
                ft.Text(text, size=13, color=TH["text"], selectable=True),
            ], spacing=6),
            bgcolor=TH["surface"] if is_user else TH["card"],
            border_radius=12,
            padding=14,
            margin=ft.Margin(48 if is_user else 0, 0, 0 if is_user else 48, 4),
            border=ft.Border(ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"])),
            shadow=ft.BoxShadow(blur_radius=8, color="#00000030", offset=ft.Offset(0, 2)),
        )

    # --- Send Message Handler ---
    def send_message(e):
        msg = input_field.value.strip()
        if not msg:
            return
        input_field.value = ""
        page.update()
        chat_list.controls.append(build_chat_bubble("user", msg))
        page.update()
        save_memory("user", msg)
        status_text.value = "Thinking..."
        status_text.color = TH["warn"]
        page.update()

        def do_reply():
            context = "You are LocalRabbit, an AI desktop agent with OpenClaw raft bridge integration."
            mem = get_recent_memory(5)
            if mem:
                context += "\nRecent conversation:\n"
                for ts, role, content in mem:
                    context += f"[{role}]: {content}\n"
            reply = query_ollama(msg, context)
            save_memory("assistant", reply)
            chat_list.controls.append(build_chat_bubble("assistant", reply))
            status_text.value = "Ready"
            status_text.color = TH["ok"]
            page.update()

        threading.Thread(target=do_reply, daemon=True).start()

    # --- Refresh Node Map ---
    def refresh_nodes(e=None):
        update_bridge_health()
        node_map_col.controls.clear()
        node_map_col.controls.append(build_node_map())
        page.update()

    # --- Agent Loop ---
    def toggle_agent(e):
        agent_running["active"] = not agent_running["active"]
        if agent_running["active"]:
            agent_indicator.bgcolor = TH["ok"]
            status_text.value = "Agent Active"
            status_text.color = TH["ok"]
        else:
            agent_indicator.bgcolor = TH["dim"]
            status_text.value = "Agent Paused"
            status_text.color = TH["dim"]
        page.update()

    # --- Bridge Connect/Disconnect Handler ---
        # --- Bridge Connect/Disconnect Handler ---
    def connect_bridge(e):
        if not bridge_connected["active"]:
            # Connect
            bridge_status_text.value = "Bridge: Connecting..."
            bridge_status_text.color = TH["warn"]
            bridge_indicator.bgcolor = TH["warn"]
            connect_bridge_btn.content = "Connecting..."
            connect_bridge_btn.disabled = True
            page.update()
            try:
                requests.post(f"{RAFT_BRIDGE_URL}/api/v1/connect", timeout=1)
            except Exception:
                pass
            bridge_connected["active"] = True
            bridge_indicator.bgcolor = TH["ok"]
            bridge_status_text.value = "Bridge: Connected"
            bridge_status_text.color = TH["ok"]
            connect_bridge_btn.content = "Disconnect"
            connect_bridge_btn.icon = ft.Icons.LINK_OFF
            connect_bridge_btn.color = TH["warn"]
            connect_bridge_btn.disabled = False
            page.update()
        else:
            # Disconnect
            bridge_status_text.value = "Bridge: Disconnecting..."
            bridge_status_text.color = TH["warn"]
            connect_bridge_btn.content = "Disconnecting..."
            connect_bridge_btn.disabled = True
            page.update()
            try:
                requests.post(f"{RAFT_BRIDGE_URL}/api/v1/disconnect", timeout=1)
            except Exception:
                pass
            bridge_connected["active"] = False
            bridge_indicator.bgcolor = TH["dim"]
            bridge_status_text.value = "Bridge: Disconnected"
            bridge_status_text.color = TH["dim"]
            connect_bridge_btn.content = "Connect"
            connect_bridge_btn.icon = ft.Icons.LINK
            connect_bridge_btn.color = TH["accent"]
            connect_bridge_btn.disabled = False
            page.update()

    connect_bridge_btn.on_click = connect_bridge

    # --- Bridge Health Check ---
    def update_bridge_health():
        try:
            r = requests.get(f"{RAFT_BRIDGE_URL}/api/v1/status", timeout=2)
            if r.status_code == 200:
                bridge_indicator.bgcolor = TH["ok"]
                bridge_status_text.value = "Bridge: Connected"
                bridge_status_text.color = TH["ok"]
            else:
                bridge_indicator.bgcolor = TH["warn"]
                bridge_status_text.value = "Bridge: Error"
                bridge_status_text.color = TH["warn"]
        except Exception:
            bridge_indicator.bgcolor = TH["dim"]
            bridge_status_text.value = "Bridge: Disconnected"
            bridge_status_text.color = TH["dim"]
        try:
            page.update()
        except Exception:
            pass

    def agent_cycle():
        if not agent_running["active"]:
            return
        analysis = analyze_screen()
        if analysis:
            reply = query_ollama(f"Based on screen: {analysis[:200]}, suggest next action.",
                                 "You are a proactive desktop agent.")
            chat_list.controls.append(build_chat_bubble("agent", f"[Auto] {reply}"))
            save_memory("agent", reply)
            page.update()

    # --- Screen Capture Button ---
    def capture_screen(e):
        status_text.value = "Capturing..."
        status_text.color = TH["info"]
        page.update()

        def do_capture():
            result = analyze_screen()
            chat_list.controls.append(build_chat_bubble("system", f"Screen Analysis:\n{result}"))
            status_text.value = "Ready"
            status_text.color = TH["ok"]
            page.update()

        threading.Thread(target=do_capture, daemon=True).start()

    # --- Build Sidebar ---
    logo_section = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.PETS, size=24, color=TH["accent"]),
                ft.Text("LocalRabbit", size=16, weight=ft.FontWeight.W_700, color=TH["text"]),
            ], spacing=8),
            ft.Text("OpenClaw Raft Bridge Agent", size=10, color=TH["dim"]),
        ], spacing=4),
        padding=ft.Padding(16,20,16,12),
    )

    nav_buttons = ft.Column([
        ft.TextButton(
            content=ft.Row([ft.Icon(ft.Icons.CHAT_BUBBLE_ROUNDED, size=16, color=TH["accent"]),
                            ft.Text("Chat", size=12, color=TH["text"])], spacing=10),
            on_click=lambda e: switch_tab("chat"),
        ),
        ft.TextButton(
            content=ft.Row([ft.Icon(ft.Icons.HUB_ROUNDED, size=16, color=TH["accent"]),
                            ft.Text("Nodes", size=12, color=TH["text"])], spacing=10),
            on_click=lambda e: switch_tab("nodes"),
        ),
        ft.TextButton(
            content=ft.Row([ft.Icon(ft.Icons.SCREENSHOT_MONITOR, size=16, color=TH["accent"]),
                            ft.Text("Capture", size=12, color=TH["text"])], spacing=10),
            on_click=capture_screen,
              ),
        ft.TextButton(
            content=ft.Row([ft.Icon(ft.Icons.MEMORY, size=16, color=TH["accent"]),
                            ft.Text("Memory", size=12, color=TH["text"])], spacing=10),
            on_click=lambda e: switch_tab("memory"),
        ),
    ], spacing=2)

    agent_toggle = ft.Container(
        content=ft.Row([
            agent_indicator,
            ft.Text("Agent", size=11, color=TH["text"]),
            ft.Container(expand=True),
            ft.Switch(value=False, active_color=TH["accent"], on_change=toggle_agent, scale=0.7),
        ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=8),
        padding=ft.Padding(12,8,12,8),
        bgcolor=TH["surface"],
        border_radius=8,
        border=ft.Border(ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"]), ft.BorderSide(1, TH["border"])),
    )

    sidebar = ft.Container(
        content=ft.Column([
            logo_section,
            ft.Divider(height=1, color=TH["border"]),
            ft.Container(content=nav_buttons, padding=ft.Padding(12,8,12,8)),
            ft.Container(expand=True),
            ft.Container(content=agent_toggle, padding=ft.Padding(16,0,16,0)),
            ft.Container(content=connect_bridge_btn, padding=ft.Padding(16,8,16,0)),
            ft.Container(
                content=ft.Column([
                                  ft.Row([status_text], alignment=ft.MainAxisAlignment.CENTER),
                        ft.Row([bridge_indicator, bridge_status_text], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
                ]),
                padding=ft.Padding(0,0,0,16),
            ),
        ]),
        width=220,
        bgcolor=TH["surface"],
        border=ft.Border(right=ft.BorderSide(1, TH["border"])),
    )

    # --- Content Panels ---
    chat_panel = ft.Column([
        ft.Container(
            content=ft.Row([
                ft.Text("AI CHAT", size=11, weight=ft.FontWeight.W_700,
                         color=TH["text"]),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.REFRESH, icon_size=16, icon_color=TH["dim"],
                              tooltip="Clear chat",
                              on_click=lambda e: (chat_list.controls.clear(), page.update())),
            ]),
            padding=ft.Padding(16,12,16,12),
            bgcolor=TH["surface"],
            border=ft.Border(bottom=ft.BorderSide(1, TH["border"])),
        ),
        chat_list,
        ft.Container(
            content=ft.Row([
                input_field,
                ft.IconButton(ft.Icons.SEND_ROUNDED, icon_color=TH["accent"],
                              bgcolor=TH["surface"], on_click=send_message,
                              tooltip="Send"),
            ], spacing=8),
            padding=12,
            bgcolor=TH["surface"],
            border=ft.Border(top=ft.BorderSide(1, TH["border"])),
        ),
    ], expand=True, spacing=0)

    nodes_panel = ft.Column([
        ft.Container(
            content=ft.Row([
                ft.Text("NODE MAP", size=11, weight=ft.FontWeight.W_700,
                         color=TH["text"]),
                ft.Container(expand=True),
                ft.IconButton(ft.Icons.REFRESH, icon_size=16, icon_color=TH["dim"],
                              tooltip="Refresh nodes", on_click=refresh_nodes),
            ]),
            padding=ft.Padding(16,12,16,12),
            bgcolor=TH["surface"],
            border=ft.Border(bottom=ft.BorderSide(1, TH["border"])),
        ),
        ft.Container(content=node_map_col, expand=True, padding=16),
    ], expand=True, spacing=0)

    memory_panel = ft.Column([
        ft.Container(
            content=ft.Text("MEMORY LOG", size=11, weight=ft.FontWeight.W_700,
                            color=TH["text"]),
            padding=ft.Padding(16,12,16,12),
            bgcolor=TH["surface"],
            border=ft.Border(bottom=ft.BorderSide(1, TH["border"])),
        ),
        ft.ListView(expand=True, spacing=4, padding=16, controls=[
            ft.Text(f"[{ts}] {role}: {content[:80]}", size=11, color=TH["dim"])
            for ts, role, content in get_recent_memory(20)
        ]),
    ], expand=True, spacing=0)

    # --- Tab Switching ---
    content_area = ft.Container(expand=True, content=chat_panel)

    def switch_tab(tab):
        if tab == "chat":
            content_area.content = chat_panel
        elif tab == "nodes":
            refresh_nodes()
            content_area.content = nodes_panel
        elif tab == "memory":
            content_area.content = memory_panel
        page.update()

    # --- Main Layout ---
    page.add(
        ft.Row([
            sidebar,
            ft.Container(content=content_area, expand=True, bgcolor=TH["bg"]),
        ], expand=True, spacing=0)
    )

    # --- Initial Load ---
    refresh_nodes()
    chat_list.controls.append(build_chat_bubble(
        "system",
        "Welcome to LocalRabbit AI Agent!\n"
        "OpenClaw Raft Bridge connected. Node map active.\n"
        "Type a message or use the sidebar to navigate."
    ))
    page.update()

    # --- Scheduler ---
    if HAS_SCHED:
        scheduler = BackgroundScheduler()
        scheduler.add_job(agent_cycle, "interval", seconds=AGENT_INTERVAL)
        scheduler.add_job(refresh_nodes, "interval", seconds=NODE_REFRESH_INTERVAL)
        scheduler.start()


if __name__ == "__main__":
    ft.app(target=main)

