# utils/hotkeys.py - Hotkey detection using ctypes (Windows API)
# Replaces the 'keyboard' package dependency with native Windows calls

import ctypes

# Virtual key codes
VK_CONTROL = 0x11
VK_SHIFT = 0x10
VK_Q = 0x51
VK_W = 0x57
VK_C = 0x43

def _is_key_pressed(vk_code):
    """Check if a key is currently pressed using Windows API."""
    return ctypes.windll.user32.GetAsyncKeyState(vk_code) & 0x8000 != 0

def kill_switch_pressed():
    """Check if kill switch (Ctrl+Shift+Q) is pressed."""
    return (_is_key_pressed(VK_CONTROL) and
            _is_key_pressed(VK_SHIFT) and
            _is_key_pressed(VK_Q))

def watch_toggle_pressed():
    """Check if watch toggle (Ctrl+Shift+W) is pressed."""
    return (_is_key_pressed(VK_CONTROL) and
            _is_key_pressed(VK_SHIFT) and
            _is_key_pressed(VK_W))

def confirm_action_pressed():
    """Check if confirm action (Ctrl+Shift+C) is pressed."""
    return (_is_key_pressed(VK_CONTROL) and
            _is_key_pressed(VK_SHIFT) and
            _is_key_pressed(VK_C))
