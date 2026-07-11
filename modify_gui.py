import re

with open('localrabbit_gui.py', 'r') as f:
    content = f.read()

# 1. Add self._recording_session = None after self.output_queue = queue.Queue()
old_state = '        self.output_queue = queue.Queue()'
new_state = old_state + '\n        self._recording_session = None'
content = content.replace(old_state, new_state, 1)

# 2. Add Record Everything to the modes list after List Workflows
old_list = '("List Workflows", "View saved workflows", self._run_list_workflows),'
new_list = old_list + '\n            ("Record Everything", "Continuous screen recording", self._run_record_everything),'
content = content.replace(old_list, new_list, 1)

# 3. Add record_btn reference in the button creation loop
old_append = '            self.mode_buttons.append(btn)'
new_append = '            if text == "Record Everything":\n                self.record_btn = btn\n            self.mode_buttons.append(btn)'
content = content.replace(old_append, new_append, 1)

# 4. Add the _run_record_everything method before def main():
new_method = '''
    def _run_record_everything(self):
        """Start or stop continuous screen recording."""
        if self._recording_session is not None:
            # Stop recording
            self._log_message("INFO", "Stopping Record Everything mode...")
            try:
                self._recording_session.stop()
                self._log_message("SUCCESS", "Recording stopped. Session saved.")
            except Exception as e:
                self._log_message("ERROR", f"Error stopping recording: {e}")
            self._recording_session = None
            self.record_btn.configure(text="Record Everything")
            return

        # Start recording
        self._log_message("INFO", "Starting Record Everything mode...")
        self.record_btn.configure(text="Stop Recording")

        def task():
            from core.screen_recorder import RecordingSession, start_recording
            session = start_recording()
            self._recording_session = session
            self._log_message("SUCCESS", "Recording started. Click 'Stop Recording' to end.")

        self._run_in_thread(task, "Record Everything")

'''

content = content.replace('\ndef main():', new_method + 'def main():', 1)

with open('localrabbit_gui.py', 'w') as f:
    f.write(content)

print('Modifications applied successfully!')
