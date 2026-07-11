"""
Patch script to add sync status bar to localrabbit_flet.py
Adds Gateway (port 18789) and Raft Bridge (port 56894) health indicators
"""
import os

filepath = r'C:\Users\dbshe\Desktop\localrabbit\localrabbit_flet.py'

with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# Build the new file content
new_lines = []
i = 0
while i < len(lines):
    line = lines[i]

    # 1. After RECORD_SECONDS = 5, add sync config constants
    if line.strip() == 'RECORD_SECONDS = 5':
        new_lines.append(line)
        new_lines.append('\n')
        new_lines.append('# ===================================================================\n')
        new_lines.append('# SYNC STATUS CONFIGURATION (OpenClaw Gateway + Raft Bridge)\n')
        new_lines.append('# ===================================================================\n')
        new_lines.append("GATEWAY_URL = 'http://127.0.0.1:18789'\n")
        new_lines.append("RAFT_BRIDGE_URL = 'http://127.0.0.1:56894'\n")
        new_lines.append("RAFT_PROFILE = 'local-rabbit'\n")
        new_lines.append("RAFT_NODE_ID = 'bc951a05-84cc-4b58-9256-2ca30417e6e9'\n")
        new_lines.append("SYNC_CHECK_INTERVAL = 10  # seconds between health checks\n")
        i += 1
        continue

    # 2. After check_ollama_connection function, add gateway and raft health checks
    if line.strip() == 'return False, []' and i > 0 and 'except Exception' in lines[i-1]:
        # Check if this is the end of check_ollama_connection
        # Look back to confirm we're in check_ollama_connection
        found_func = False
        for j in range(max(0, i-10), i):
            if 'def check_ollama_connection' in lines[j]:
                found_func = True
                break
        if found_func:
            new_lines.append(line)
            new_lines.append('\n')
            new_lines.append('def check_gateway_health():\n')
            new_lines.append('    """Check OpenClaw Gateway health on port 18789"""\n')
            new_lines.append('    try:\n')
            new_lines.append('        resp = requests.get(f"{GATEWAY_URL}/health", timeout=2)\n')
            new_lines.append('        if resp.status_code == 200:\n')
            new_lines.append('            data = resp.json()\n')
            new_lines.append('            return data.get("ok", False), data.get("status", "unknown")\n')
            new_lines.append('        return False, f"HTTP {resp.status_code}"\n')
            new_lines.append('    except Exception as e:\n')
            new_lines.append('        return False, "offline"\n')
            new_lines.append('\n')
            new_lines.append('def check_raft_bridge_health():\n')
            new_lines.append('    """Check Raft Bridge health on port 56894"""\n')
            new_lines.append('    try:\n')
            new_lines.append('        resp = requests.get(f"{RAFT_BRIDGE_URL}/health", timeout=2)\n')
            new_lines.append('        if resp.status_code == 200:\n')
            new_lines.append('            data = resp.json()\n')
            new_lines.append('            return data.get("status", "") == "ok", data.get("profile", "unknown")\n')
            new_lines.append('        return False, f"HTTP {resp.status_code}"\n')
            new_lines.append('    except Exception as e:\n')
            new_lines.append('        return False, "offline"\n')
            i += 1
            continue

    # 3. After "status_indicator = ft.Container(...)" block, add sync status bar
    if line.strip() == '# Agent status indicator':
        # Insert sync status bar before agent status indicator
        new_lines.append('    # Sync status bar (Gateway + Raft Bridge)\n')
        new_lines.append('    gw_ok, gw_status = check_gateway_health()\n')
        new_lines.append('    raft_ok, raft_info = check_raft_bridge_health()\n')
        new_lines.append('    gw_color = ft.Colors.GREEN if gw_ok else ft.Colors.RED\n')
        new_lines.append('    raft_color = ft.Colors.GREEN if raft_ok else ft.Colors.RED\n')
        new_lines.append('    gw_label = ft.Text("GW", size=10, color=gw_color, weight=ft.FontWeight.BOLD)\n')
        new_lines.append('    raft_label = ft.Text("RAFT", size=10, color=raft_color, weight=ft.FontWeight.BOLD)\n')
        new_lines.append('    gw_dot = ft.Icon(ft.Icons.CIRCLE, color=gw_color, size=8)\n')
        new_lines.append('    raft_dot = ft.Icon(ft.Icons.CIRCLE, color=raft_color, size=8)\n')
        new_lines.append('\n')
        new_lines.append('    sync_status_bar = ft.Container(\n')
        new_lines.append('        content=ft.Row([\n')
        new_lines.append('            ft.Text("SYNC", size=10, color=ft.Colors.WHITE70, weight=ft.FontWeight.BOLD),\n')
        new_lines.append('            ft.Container(width=1, height=12, bgcolor=ft.Colors.WHITE24),\n')
        new_lines.append('            gw_dot,\n')
        new_lines.append('            gw_label,\n')
        new_lines.append('            ft.Container(width=1, height=12, bgcolor=ft.Colors.WHITE24),\n')
        new_lines.append('            raft_dot,\n')
        new_lines.append('            raft_label,\n')
        new_lines.append('        ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),\n')
        new_lines.append('        padding=ft.padding.symmetric(horizontal=10, vertical=4),\n')
        new_lines.append('        border_radius=4,\n')
        new_lines.append('        bgcolor=ft.Colors.with_opacity(0.3, ft.Colors.BLACK),\n')
        new_lines.append('        border=ft.border.all(1, ft.Colors.WHITE24),\n')
        new_lines.append('    )\n')
        new_lines.append('\n')
        new_lines.append(line)
        i += 1
        continue

    # 4. In the sidebar, add sync_status_bar before agent_status
    if line.strip() == 'agent_status,':
        new_lines.append('            sync_status_bar,\n')
        new_lines.append(line)
        i += 1
        continue

    # 5. After page.on_close = on_close, add the sync refresh timer
    if line.strip() == 'page.on_close = on_close':
        new_lines.append(line)
        new_lines.append('\n')
        new_lines.append('    # Periodic sync status refresh\n')
        new_lines.append('    def refresh_sync_status():\n')
        new_lines.append('        while True:\n')
        new_lines.append('            time.sleep(SYNC_CHECK_INTERVAL)\n')
        new_lines.append('            try:\n')
        new_lines.append('                gw_ok_new, gw_st = check_gateway_health()\n')
        new_lines.append('                raft_ok_new, raft_st = check_raft_bridge_health()\n')
        new_lines.append('                gw_c = ft.Colors.GREEN if gw_ok_new else ft.Colors.RED\n')
        new_lines.append('                raft_c = ft.Colors.GREEN if raft_ok_new else ft.Colors.RED\n')
        new_lines.append('                gw_dot.color = gw_c\n')
        new_lines.append('                gw_label.color = gw_c\n')
        new_lines.append('                raft_dot.color = raft_c\n')
        new_lines.append('                raft_label.color = raft_c\n')
        new_lines.append('                page.update()\n')
        new_lines.append('            except Exception:\n')
        new_lines.append('                pass\n')
        new_lines.append('    threading.Thread(target=refresh_sync_status, daemon=True).start()\n')
        i += 1
        continue

    # 6. After the welcome messages section, add sync status log messages
    # Look for the line with "Type a task below and press Run"
    if '  Type a task below and press Run, or use voice input.' in line:
        new_lines.append(line)
        # Add sync status log messages
        new_lines.append('    log_message("")\n')
        new_lines.append('    log_message("  [Sync] OpenClaw Bridge Status:", ft.Colors.BLUE_200)\n')
        new_lines.append('    gw_ok2, gw_st2 = check_gateway_health()\n')
        new_lines.append('    raft_ok2, raft_st2 = check_raft_bridge_health()\n')
        new_lines.append('    log_message(f"    Gateway (:{GATEWAY_URL.split(chr(58))[-1].split(chr(47))[0]}): {chr(39)LIVE{chr(39) if gw_ok2 else chr(39)OFFLINE{chr(39)}} [{gw_st2}]",\n')
        new_lines.append('                ft.Colors.GREEN if gw_ok2 else ft.Colors.RED)\n')
        new_lines.append('    log_message(f"    Raft Bridge (:{RAFT_BRIDGE_URL.split(chr(58))[-1].split(chr(47))[0]}): {chr(39)OK{chr(39) if raft_ok2 else chr(39)OFFLINE{chr(39)}} [profile: {raft_st2}]",\n')
        new_lines.append('                ft.Colors.GREEN if raft_ok2 else ft.Colors.RED)\n')
        i += 1
        continue

    new_lines.append(line)
    i += 1

# Write the modified file
with open(filepath, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("SUCCESS: localrabbit_flet.py patched with sync status bar")
print("Changes made:")
print("  1. Added SYNC config constants (GATEWAY_URL, RAFT_BRIDGE_URL, etc.)")
print("  2. Added check_gateway_health() and check_raft_bridge_health() functions")
print("  3. Added compact sync status bar UI (GW + RAFT indicators)")
print("  4. Added sync status bar to sidebar")
print("  5. Added periodic refresh thread for live updates")
print("  6. Added sync status log messages on startup")
