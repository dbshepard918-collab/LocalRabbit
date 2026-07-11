import re
f = open('localrabbit_flet.py', 'r')
lines = f.readlines()
f.close()

# Fix 1: Add page.scroll = None after page.bgcolor line
for i, line in enumerate(lines):
    if 'page.bgcolor' in line and '#0f0f14' in line:
        lines.insert(i+1, '    page.scroll = None\n')
        break

# Fix 2: Add expand=True to the page.add Row
for i, line in enumerate(lines):
    if 'page.add(ft.Row([sidebar' in line:
        lines[i] = line.replace('page.add(ft.Row([sidebar, ft.VerticalDivider(width=1), ft.Container(content=main_content, expand=True)]))', 'page.add(ft.Row([sidebar, ft.VerticalDivider(width=1), ft.Container(content=main_content, expand=True)], expand=True))')
        break

f = open('localrabbit_flet.py', 'w')
f.writelines(lines)
f.close()
print('Fixes applied successfully')
