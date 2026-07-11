"""
Fix script to update _run_watch_mode in localrabbit_gui.py
"""
import re

filepath = 'localrabbit_gui.py'

with open(filepath, 'r', encoding='utf-8') as f:
    content = f.read()

# Find the _run_watch_mode function and replace it
# We'll use a regex to find from "def _run_watch_mode" to the next "def " at the same indent level

old_pattern = r'(    def _run_watch_mode\(self\):.*?)(\n    def )'

match = re.search(old_pattern, content, re.DOTALL)
if match:
    old_func = match.group(1)
    print(f'Found _run_watch_mode function ({len(old_func)} chars)')
    print('First 200 chars:')
    print(old_func[:200])
    print('...')
else:
    print('ERROR: Could not find _run_watch_mode function!')
    exit(1)

new_func = '''    def _run_watch_mode(self):
        """Start Watch Mode - DLAM Autonomous Computer Control."""
        from core.watcher import WatchMode
        
        self._watcher = WatchMode()
        self._log_message("info", "[DLAM] Watch Mode ACTIVE - Autonomous Computer Control")
        self._log_message("info", "[DLAM] Type a command below and press Enter to execute.")
        self._log_message("info", "[DLAM] Examples: 'Open Notepad', 'Click the Start menu', 'Type hello world'")
        
        self._show_input("DLAM Command:", "Type what you want the AI to do...",
                        self._execute_watch_command)
    
    def _execute_watch_command(self):
        """Execute a DLAM Watch Mode command."""
        command = self.input_entry.get().strip()
        if not command:
            return
        self.input_entry.delete(0, "end")
        
        self._log_message("info", f"[DLAM] Command: {command}")
        
        def task():
            try:
                self._watcher._execute_command(command)
            except Exception as e:
                print(f"[DLAM] Error: {e}")
        
        self._run_in_thread(task, "DLAM Action")
'''

new_content = content[:match.start()] + new_func + '\n    def ' + content[match.end():]

with open(filepath, 'w', encoding='utf-8') as f:
    f.write(new_content)

print('\nSuccessfully updated localrabbit_gui.py!')
print('- Replaced _run_watch_mode with enhanced version')
print('- Added _execute_watch_command method')