filepath = r'C:\Users\dbshe\Desktop\localrabbit\localrabbit_flet.py'
with open(filepath, 'r', encoding='utf-8') as f:
    lines = f.readlines()

i = 0
while i < len(lines):
    if 'gw_ok2, gw_st2 = check_gateway_health()' in lines[i]:
        end = i + 1
        while end < len(lines) and end < i + 8:
            if 'ft.Colors.GREEN if raft_ok2 else ft.Colors.RED)' in lines[end]:
                end += 1
                break
            end += 1
        indent = '    '
        new_lines = [
            indent + 'gw_ok2, gw_st2 = check_gateway_health()\n',
            indent + 'raft_ok2, raft_st2 = check_raft_bridge_health()\n',
            indent + 'gw_port = GATEWAY_URL.split(":")[-1].split("/")[0]\n',
            indent + 'raft_port = RAFT_BRIDGE_URL.split(":")[-1].split("/")[0]\n',
            indent + 'gw_status_text = "LIVE" if gw_ok2 else "OFFLINE"\n',
            indent + 'raft_status_text = "OK" if raft_ok2 else "OFFLINE"\n',
            indent + 'log_message(f"    Gateway (:{gw_port}): {gw_status_text} [{gw_st2}]",\n',
            indent + '            ft.Colors.GREEN if gw_ok2 else ft.Colors.RED)\n',
            indent + 'log_message(f"    Raft Bridge (:{raft_port}): {raft_status_text} [profile: {raft_st2}]",\n',
            indent + '            ft.Colors.GREEN if raft_ok2 else ft.Colors.RED)\n',
        ]
        lines[i:end] = new_lines
        break
    i += 1

with open(filepath, 'w', encoding='utf-8') as f:
    f.writelines(lines)
print('Fixed!')
