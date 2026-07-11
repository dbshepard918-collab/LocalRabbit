import re

f = open('localrabbit_flet.py', 'r')
content = f.read()
f.close()

# Fix ft.border.only(...) -> ft.Border(...)
# ft.border.only accepts keyword args like left=, right=, top=, bottom=
# Need to convert to ft.Border(left=..., top=..., right=..., bottom=...)
content = content.replace('ft.border.only(', 'ft.Border(')

f = open('localrabbit_flet.py', 'w')
f.write(content)
f.close()
print('Fixed border.only')
