"""
patch_nodes.py - Patches localrabbit_flet.py to add Node Mapping display
Reads the file using pathlib, adds node discovery + UI section, writes back.
"""
from pathlib import Path
import re

target = Path(r"C:\Users\dbshe\Desktop\localrabbit\localrabbit_flet.py")
src = target.read_text(encoding="utf-8")

# ============================================================
# PATCH 1: Add node discovery imports and config after existing config
# ============================================================
node_config = """
# ================================================================
# NODE MAPPING CONFIGURATION
# ================================================================
NODE_REFRESH_INTERVAL = 15
OPENCLAW_CONFIG_PATH = Path.home() / ".openclaw" / "openclaw.json"
TH_BG = "#0a0a10"
TH_SURFACE = "#12121c"
TH_CARD = "#1a1a2e"
TH_ACCENT = "#7c3aed"
TH_GLOW = "#a78bfa"
TH_OK = "#10b981"
TH_WARN = "#f59e0b"
TH_ERR = "#ef4444"
TH_INFO = "#06b6d4"
TH_TEXT = "#e2e8f0"
TH_DIM = "#94a3b8"
TH_BORDER = "#2d2d44"
"""

# Insert after SYNC_CHECK_INTERVAL line
if "NODE_REFRESH_INTERVAL" not in src:
    src = src.replace(
        "SYNC_CHECK_INTERVAL = 10",
        "SYNC_CHECK_INTERVAL = 10" + node_config
    )

# ============================================================
# PATCH 2: Add pathlib import if not present
# ============================================================
if "from pathlib import Path" not in src:
    src = src.replace(
        "from datetime import datetime",
        "from pathlib import Path\nfrom datetime import datetime"
    )

# ============================================================
# PATCH 3: Add node discovery functions after check_raft_bridge_health
# ============================================================
node_funcs = '''
def load_openclaw_config():
    """Load OpenClaw config using pathlib for speed"""
    try:
        if OPENCLAW_CONFIG_PATH.exists():
            import json as _json
            return _json.loads(OPENCLAW_CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}

def get_node_latency(url):
    """Measure endpoint latency"""
    try:
        start = time.time()
        requests.get(url, timeout=2)
        return f"{int((time.time()-start)*1000)}ms"
    except Exception:
        return "timeout"

def discover_nodes():
    """Discover all connected nodes from OpenClaw raft bridge"""
    nodes = []
    config = load_openclaw_config()
    raft_cfg = config.get("channels", {}).get("raft", {})
    node_id = raft_cfg.get("nodeId", RAFT_NODE_ID)
    profile = raft_cfg.get("profile", RAFT_PROFILE)
    gw_ok, gw_st = check_gateway_health()
    raft_ok, raft_st = check_raft_bridge_health()
    # Gateway node
    nodes.append({"id": node_id[:12]+"...", "full_id": node_id,
        "name": "Gateway (Local)", "type": "gateway", "host": "127.0.0.1:18789",
        "status": "active" if gw_ok else "offline",
        "sync_state": gw_st if gw_ok else "disconnected",
        "latency": get_node_latency(GATEWAY_URL)})
    # Raft bridge node
    nodes.append({"id": profile, "full_id": f"raft-bridge-{profile}",
        "name": f"Raft Bridge ({profile})", "type": "bridge", "host": "127.0.0.1:56894",
        "status": "active" if raft_ok else "offline",
        "sync_state": raft_st if raft_ok else "disconnected",
        "latency": get_node_latency(RAFT_BRIDGE_URL)})
    # Try gateway agents API
    try:
        resp = requests.get(f"{GATEWAY_URL}/api/agents", timeout=2)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                for a in data[:5]:
                    aid = a.get("id", "unknown")
                    nodes.append({"id": aid[:12], "full_id": aid,
                        "name": a.get("name", f"Agent-{aid[:8]}"), "type": "agent",
                        "host": "local", "status": "active",
                        "sync_state": "synced", "latency": "-"})
    except Exception:
        pass
    # Try raft bridge peers
    try:
        resp = requests.get(f"{RAFT_BRIDGE_URL}/peers", timeout=2)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list):
                for p in data:
                    pid = p.get("id", "unknown")
                    nodes.append({"id": pid[:12], "full_id": pid,
                        "name": p.get("name", f"Peer-{pid[:8]}"), "type": "peer",
                        "host": p.get("host", "unknown"), "status": p.get("status", "unknown"),
                        "sync_state": p.get("sync_state", "unknown"), "latency": p.get("latency", "-")})
    except Exception:
        pass
    # Memory-core plugin node
    plugins = config.get("plugins", {}).get("allow", [])
    if "memory-core" in plugins:
        nodes.append({"id": "memory-core", "full_id": "plugin-memory-core",
            "name": "Memory Core", "type": "plugin", "host": "internal",
            "status": "active" if gw_ok else "offline",
            "sync_state": "integrated" if gw_ok else "disconnected", "latency": "-"})
    # Ollama LLM node
    ollama_ok, models_list = check_ollama_connection()
    nodes.append({"id": "ollama-llm", "full_id": "ollama-local",
        "name": "Ollama LLM", "type": "llm", "host": "localhost:11434",
        "status": "active" if ollama_ok else "offline",
        "sync_state": f"{len(models_list)} models" if ollama_ok else "disconnected",
        "latency": get_node_latency(OLLAMA_URL)})
    return nodes

def get_sync_summary():
    """Get overall sync health summary"""
    gw_ok, _ = check_gateway_health()
    raft_ok, _ = check_raft_bridge_health()
    ollama_ok, _ = check_ollama_connection()
    active = sum([gw_ok, raft_ok, ollama_ok])
    if active == 3:
        return "All Synced", TH_OK
    elif active > 0:
        return f"{active}/3 Online", TH_WARN
    else:
        return "Offline", TH_ERR

'''

if "def discover_nodes" not in src:
    # Insert after check_raft_bridge_health function
    anchor = "def query_ollama(prompt, model=MODEL):"
    src = src.replace(anchor, node_funcs + anchor)

# ============================================================
# PATCH 4: Add "Node Map" to sidebar modes list
# ============================================================
if '"Node Map"' not in src:
    src = src.replace(
        '("Watch Mode", ft.Icons.VISIBILITY)',
        '("Node Map", ft.Icons.DEVICE_HUB),\n        ("Watch Mode", ft.Icons.VISIBILITY)'
    )

# ============================================================
# PATCH 5: Add node mapping panel and refresh logic in main()
# ============================================================
node_panel_code = '''
    # ============================================================
    # NODE MAPPING DISPLAY SECTION
    # ============================================================
    node_list_view = ft.ListView(spacing=4, auto_scroll=False, expand=True)
    node_count_text = ft.Text("0 nodes", size=10, color=TH_DIM)
    node_status_text = ft.Text("Discovering...", size=11, color=TH_GLOW)

    def build_node_row(node):
        """Build a visual row for a node in the mapping display"""
        st = node.get("status", "unknown")
        sync = node.get("sync_state", "unknown")
        ntype = node.get("type", "unknown")
        dot_color = TH_OK if st == "active" else (TH_WARN if st == "syncing" else TH_ERR)
        type_icons = {"gateway": ft.Icons.CLOUD_DONE, "bridge": ft.Icons.CABLE,
            "agent": ft.Icons.SMART_TOY, "peer": ft.Icons.DEVICE_HUB,
            "plugin": ft.Icons.EXTENSION, "llm": ft.Icons.PSYCHOLOGY}
        type_colors = {"gateway": "#7c3aed", "bridge": "#06b6d4", "agent": "#f59e0b",
            "peer": "#8b5cf6", "plugin": "#10b981", "llm": "#ec4899"}
        icon = type_icons.get(ntype, ft.Icons.CIRCLE)
        tbg = type_colors.get(ntype, TH_BORDER)
        status_label = "ACTIVE" if st == "active" else ("SYNCING" if st == "syncing" else "OFFLINE")
        return ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.CIRCLE, color=dot_color, size=8),
                ft.Container(content=ft.Icon(icon, color="#ffffff", size=16),
                    bgcolor=tbg, border_radius=5, padding=4),
                ft.Column([
                    ft.Text(node.get("name", "?"), size=12, color=TH_TEXT, weight=ft.FontWeight.W_600),
                    ft.Row([
                        ft.Text(node.get("host", "-"), size=10, color=TH_DIM),
                        ft.Text("|", size=10, color=TH_BORDER),
                        ft.Text(f"Sync: {sync}", size=10, color=dot_color),
                    ], spacing=4),
                ], spacing=1, expand=True),
                ft.Container(content=ft.Text(node.get("latency", "-"), size=9, color=TH_DIM),
                    bgcolor=TH_SURFACE, border_radius=4, padding=4),
                ft.Text(status_label, size=9, color=dot_color, weight=ft.FontWeight.BOLD),
            ], spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=10, border_radius=8, bgcolor=TH_CARD,
        )

    def refresh_node_map():
        """Refresh node mapping display with current data"""
        try:
            nodes = discover_nodes()
            node_list_view.controls.clear()
            active_n = sum(1 for n in nodes if n["status"] == "active")
            node_count_text.value = f"{len(nodes)} nodes"
            node_status_text.value = f"{active_n}/{len(nodes)} active"
            node_status_text.color = TH_OK if active_n == len(nodes) else TH_WARN
            for nd in nodes:
                node_list_view.controls.append(build_node_row(nd))
            page.update()
        except Exception:
            pass

    node_mapping_section = ft.Container(
        content=ft.Column([
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.DEVICE_HUB, color=TH_GLOW, size=18),
                    ft.Text("Node Mapping", size=15, weight=ft.FontWeight.BOLD, color=TH_TEXT),
                    ft.Container(expand=True),
                    node_count_text,
                    ft.IconButton(ft.Icons.REFRESH, icon_color=TH_GLOW, icon_size=16,
                        on_click=lambda e: threading.Thread(target=refresh_node_map, daemon=True).start(),
                        tooltip="Refresh nodes"),
                ], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                padding=12,
            ),
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.INFO_OUTLINE, color=TH_DIM, size=12),
                    node_status_text,
                    ft.Container(expand=True),
                    ft.Text(f"Profile: {RAFT_PROFILE}", size=10, color=TH_DIM),
                ], spacing=6),
                padding=ft.Padding(12, 0, 12, 6),
            ),
            ft.Divider(height=1, color=TH_BORDER),
            ft.Container(content=node_list_view, expand=True, padding=8),
        ], spacing=0, expand=True),
        expand=True, bgcolor=ft.Colors.with_opacity(0.3, TH_SURFACE),
        border_radius=10, margin=10, visible=False,
    )

'''

if "node_mapping_section" not in src:
    # Insert before "# Task input" or "task_input" definition
    anchor2 = "    # Task input\n    task_input"
    if anchor2 in src:
        src = src.replace(anchor2, node_panel_code + "    # Task input\n    task_input")
    else:
        # Alternative anchor
        anchor2b = "    task_input = ft.TextField("
        src = src.replace(anchor2b, node_panel_code + "    task_input = ft.TextField(")

# ============================================================
# PATCH 6: Modify on_mode_click to show/hide node mapping
# ============================================================
old_mode_click = '''    def on_mode_click(e, mode_name):
        nonlocal current_mode
        current_mode = mode_name
        mode_title.value = mode_name
        log_message(f"Switched to: {mode_name}", ft.Colors.AMBER)
        for item in sidebar_items.controls:
            if hasattr(item, "data"):
                item.bgcolor = "#6c5ce7" if item.data == mode_name else None
        page.update()'''

new_mode_click = '''    def on_mode_click(e, mode_name):
        nonlocal current_mode
        current_mode = mode_name
        mode_title.value = mode_name
        if mode_name == "Node Map":
            node_mapping_section.visible = True
            output_log.visible = False
            threading.Thread(target=refresh_node_map, daemon=True).start()
        else:
            node_mapping_section.visible = False
            output_log.visible = True
            log_message(f"Switched to: {mode_name}", ft.Colors.AMBER)
        for item in sidebar_items.controls:
            if hasattr(item, "data"):
                item.bgcolor = "#6c5ce7" if item.data == mode_name else None
        page.update()'''

if "node_mapping_section.visible" not in src:
    src = src.replace(old_mode_click, new_mode_click)

# ============================================================
# PATCH 7: Add node_mapping_section to main content layout
# ============================================================
old_main_content = '''    # Main content area
    main_content = ft.Column([
        ft.Container(content=ft.Column([mode_title, model_info]), padding=20),
        ft.Divider(height=1, color=ft.Colors.WHITE24),
        ft.Container(content=output_log, expand=True, padding=15, bgcolor=ft.Colors.with_opacity(0.3, ft.Colors.SURFACE),
                     border_radius=8, margin=10),
        ft.Container(content=ft.Row([
            voice_btn, task_input, run_btn, schedule_btn, vision_btn, agent_toggle_btn, memory_btn
        ], spacing=10), padding=15),
    ], expand=True)'''

new_main_content = '''    # Main content area
    main_content = ft.Column([
        ft.Container(content=ft.Column([mode_title, model_info]), padding=20),
        ft.Divider(height=1, color=ft.Colors.WHITE24),
        ft.Container(content=output_log, expand=True, padding=15, bgcolor=ft.Colors.with_opacity(0.3, ft.Colors.SURFACE),
                     border_radius=8, margin=10),
        node_mapping_section,
        ft.Container(content=ft.Row([
            voice_btn, task_input, run_btn, schedule_btn, vision_btn, agent_toggle_btn, memory_btn
        ], spacing=10), padding=15),
    ], expand=True)'''

if "node_mapping_section," not in src:
    src = src.replace(old_main_content, new_main_content)

# ============================================================
# PATCH 8: Add startup node refresh and periodic refresh thread
# ============================================================
startup_code = '''
    # Node mapping initial refresh + periodic thread
    def periodic_node_refresh():
        import time as _t
        _t.sleep(3)
        refresh_node_map()
        while True:
            _t.sleep(NODE_REFRESH_INTERVAL)
            if current_mode == "Node Map":
                refresh_node_map()
    threading.Thread(target=periodic_node_refresh, daemon=True).start()

'''

if "periodic_node_refresh" not in src:
    # Insert before ft.app(target=main)
    if "ft.app(target=main)" in src:
        src = src.replace("ft.app(target=main)", startup_code + "ft.app(target=main)")

# ============================================================
# PATCH 9: Enhanced theme - update page bgcolor and sidebar colors
# ============================================================
if 'page.bgcolor = "#0f0f14"' in src:
    src = src.replace('page.bgcolor = "#0f0f14"', 'page.bgcolor = TH_BG')

# ============================================================
# PATCH 10: Add startup log for node mapping
# ============================================================
node_startup_log = '''    # Node Mapping startup info
    log_message("", ft.Colors.WHITE)
    log_message("  [Nodes] Node Mapping available - click 'Node Map' in sidebar", ft.Colors.BLUE_200)
    gw2_ok, gw2_st = check_gateway_health()
    raft2_ok, raft2_st = check_raft_bridge_health()
    gw_port = GATEWAY_URL.split(":")[-1]
    raft_port = RAFT_BRIDGE_URL.split(":")[-1]
    log_message(f"  [Sync] Gateway (:{gw_port}): {'LIVE' if gw2_ok else 'OFFLINE'} [{gw2_st}]",
                ft.Colors.GREEN if gw2_ok else ft.Colors.RED)

# Write the patched file
target.write_text(src, encoding='utf-8')
print('SUCCESS: patched')