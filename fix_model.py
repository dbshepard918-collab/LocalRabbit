c = open('localrabbit_gui.py').read()
old = '"model": "llava"'
new = '"model": "llama3.2:latest"'
c = c.replace(old, new)
open('localrabbit_gui.py', 'w').write(c)
print('GUI model fixed')
