import re

f=open('localrabbit_flet.py','r')
content=f.read()
f.close()

# 1. Add bridge health indicator UI elements after agent_indicator
old_ui = 'agent_indicator = ft.Container(width=8, height=8, border_radius=4, bgcolor=TH["dim"])'
new_ui = old_ui + '\n\n    # Bridge Health Status Indicator\n    bridge_indicator = ft.Container(width=8, height=8, border_radius=4, bgcolor=TH["dim"])\n    bridge_status_text = ft.Text("Bridge: Checking...", size=10, color=TH["dim"], weight=ft.FontWeight.W_500)'

content = content.replace(old_ui, new_ui, 1)
print('Step 1 done')

# 2. Add bridge health update function before agent_cycle
old_cycle = '    def agent_cycle():'
new_func = '    # --- Bridge Health Check ---\n'
new_func += '    def update_bridge_health():\n'
new_func += '        try:\n'
new_func += '            r = requests.get(f"{RAFT_BRIDGE_URL}/api/v1/status", timeout=2)\n'
new_func += '            if r.status_code == 200:\n'
new_func += '                bridge_indicator.bgcolor = TH["ok"]\n'
new_func += '                bridge_status_text.value = "Bridge: Connected"\n'
new_func += '                bridge_status_text.color = TH["ok"]\n'
new_func += '            else:\n'
new_func += '                bridge_indicator.bgcolor = TH["warn"]\n'
new_func += '                bridge_status_text.value = "Bridge: Error"\n'
new_func += '                bridge_status_text.color = TH["warn"]\n'
new_func += '        except Exception:\n'
new_func += '            bridge_indicator.bgcolor = TH["dim"]\n'
new_func += '            bridge_status_text.value = "Bridge: Disconnected"\n'
new_func += '            bridge_status_text.color = TH["dim"]\n'
new_func += '        try:\n'
new_func += '            page.update()\n'
new_func += '        except Exception:\n'
new_func += '            pass\n\n'
new_func += '    def agent_cycle():'

content = content.replace(old_cycle, new_func, 1)
print('Step 2 done')

# 3. Add bridge health row in sidebar after status_text row
old_row = 'ft.Row([status_text], alignment=ft.MainAxisAlignment.CENTER),'
new_row = old_row + '\n                        ft.Row([bridge_indicator, bridge_status_text], alignment=ft.MainAxisAlignment.CENTER, spacing=6),'

content = content.replace(old_row, new_row, 1)
print('Step 3 done')

# 4. Call update_bridge_health in refresh_nodes
old_refresh = '    def refresh_nodes(e=None):\n        node_map_col.controls.clear()'
new_refresh = '    def refresh_nodes(e=None):\n        update_bridge_health()\n        node_map_col.controls.clear()'

content = content.replace(old_refresh, new_refresh, 1)
print('Step 4 done')

f=open('localrabbit_flet.py','w')
f.write(content)
f.close()
print('All bridge health indicator changes applied!')
