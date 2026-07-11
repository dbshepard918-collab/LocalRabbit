import os

f = open('localrabbit_gui.py', 'r')
content = f.read()
f.close()

old1 = 'self.after(0, lambda: self._log_message("error", f"Error: {str(e)}"))'
new1 = 'err_msg = str(e)\n                    self.after(0, lambda msg=err_msg: self._log_message("error", f"Error: {msg}"))'
content = content.replace(old1, new1)

content = content.replace('from core.watcher import Watcher', 'from core.watcher import WatchMode')
content = content.replace('watcher = Watcher(config=self.config)', 'watcher = WatchMode()')

f = open('localrabbit_gui.py', 'w')
f.write(content)
f.close()
print('GUI fixes applied successfully')
print(f'File size: {len(content)} bytes')
