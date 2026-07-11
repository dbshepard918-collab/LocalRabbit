with open('localrabbit_flet.py', 'r') as f:
    content = f.read()

# Step 1: Add bridge_connected state
old1 = '    agent_running = {"active": False}'
new1 = old1 + '\n    bridge_connected = {"active": False}'
if old1 in content:
    content = content.replace(old1, new1, 1)
    print("Step1 OK")
else:
    print("Step1 SKIP")

# Step 2: Add connect_bridge_btn UI element
old2 = '    bridge_status_text = ft.Text("Bridge: Checking...", size=10, color=TH["dim"], weight=ft.FontWeight.W_500)'
new2 = old2 + '\n\n    connect_bridge_btn = ft.ElevatedButton(\n        text="Connect",\n        icon=ft.Icons.LINK,\n        height=32,\n        bgcolor=TH["surface"],\n        color=TH["accent"],\n    )'
if old2 in content:
    content = content.replace(old2, new2, 1)
    print("Step2 OK")
else:
    print("Step2 SKIP")

# Step 3: Add connect_bridge handler before Bridge Health Check
old3 = '    # --- Bridge Health Check ---\n    def update_bridge_health():'
handler = '''    # --- Bridge Connect/Disconnect Handler ---
    def connect_bridge(e):
        import threading
        def do_connect():
            try:
                if not bridge_connected["active"]:
                    bridge_status_text.value = "Bridge: Connecting..."
                    bridge_status_text.color = TH["warn"]
                    bridge_indicator.bgcolor = TH["warn"]
                    connect_bridge_btn.text = "Connecting..."
                    connect_bridge_btn.disabled = True
                    try:
                        page.update()
                    except Exception:
                        pass
                    try:
                        r = requests.post(f"{RAFT_BRIDGE_URL}/api/v1/connect", timeout=5)
                    except Exception:
                        pass
                    bridge_connected["active"] = True
                    bridge_indicator.bgcolor = TH["ok"]
                    bridge_status_text.value = "Bridge: Connected"
                    bridge_status_text.color = TH["ok"]
                    connect_bridge_btn.text = "Disconnect"
                    connect_bridge_btn.icon = ft.Icons.LINK_OFF
                    connect_bridge_btn.color = TH["warn"]
                else:
                    bridge_status_text.value = "Bridge: Disconnecting..."
                    bridge_status_text.color = TH["warn"]
                    connect_bridge_btn.text = "Disconnecting..."
                    connect_bridge_btn.disabled = True
                    try:
                        page.update()
                    except Exception:
                        pass
                    try:
                        requests.post(f"{RAFT_BRIDGE_URL}/api/v1/disconnect", timeout=5)
                    except Exception:
                        pass
                    bridge_connected["active"] = False
                    bridge_indicator.bgcolor = TH["dim"]
                    bridge_status_text.value = "Bridge: Disconnected"
                    bridge_status_text.color = TH["dim"]
                    connect_bridge_btn.text = "Connect"
                    connect_bridge_btn.icon = ft.Icons.LINK
                    connect_bridge_btn.color = TH["accent"]
            except Exception:
                pass
            connect_bridge_btn.disabled = False
            try:
                page.update()
            except Exception:
                pass
        threading.Thread(target=do_connect, daemon=True).start()

    connect_bridge_btn.on_click = connect_bridge

'''
new3 = handler + '    # --- Bridge Health Check ---\n    def update_bridge_health():'
if old3 in content:
    content = content.replace(old3, new3, 1)
    print("Step3 OK")
else:
    print("Step3 SKIP")

# Step 4: Add button to sidebar
old4 = '        ft.Container(content=agent_toggle, padding=ft.Padding(16,0,16,0)),\n        ft.Container('
new4 = '        ft.Container(content=agent_toggle, padding=ft.Padding(16,0,16,0)),\n        ft.Container(content=connect_bridge_btn, padding=ft.Padding(16,8,16,0), alignment=ft.alignment.center),\n        ft.Container('
if old4 in content:
    content = content.replace(old4, new4, 1)
    print("Step4 OK")
else:
    print("Step4 SKIP")

with open('localrabbit_flet.py', 'w') as f:
    f.write(content)
print("Done!")