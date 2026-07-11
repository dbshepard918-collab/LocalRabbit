import os

filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "localrabbit_gui.py")

with open(filepath, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Replace COLORS dict
old_colors = '''COLORS = {
    "bg_dark": "#1a1a2e",
    "bg_card": "#16213e",
    "bg_card_hover": "#1a2744",
    "accent": "#0f3460",
    "accent_light": "#533483",
    "primary": "#e94560",
    "primary_hover": "#ff6b6b",
    "text": "#ffffff",
    "text_dim": "#a0a0b0",
    "success": "#00d4aa",
    "warning": "#ffa502",
    "error": "#ff4757",
    "border": "#2a2a4a",
}'''

new_colors = '''COLORS = {
    "bg_dark": "#0f0f14",
    "bg_card": "#1a1b23",
    "bg_card_hover": "#252630",
    "accent": "#6c5ce7",
    "accent_light": "#a29bfe",
    "primary": "#00cec9",
    "primary_hover": "#55efc4",
    "text": "#f8f9fa",
    "text_dim": "#8b95a2",
    "success": "#00b894",
    "warning": "#fdcb6e",
    "error": "#e17055",
    "border": "#2d2e3a",
    "sidebar_bg": "#12131a",
    "input_bg": "#1e1f2b",
    "button_active": "#6c5ce7",
    "glow": "#6c5ce740",
}'''

content = content.replace(old_colors, new_colors)
print("1. COLORS dict replaced" if new_colors in content else "1. COLORS FAILED")

# 6. Add FONTS dict after COLORS closing brace
old_after_colors = '''}\n\n\nclass OutputRedirector:'''
new_after_colors = '''}\n\n# Modern font configuration\nFONTS = {\n    "heading": ("Segoe UI", 28, "bold"),\n    "subheading": ("Segoe UI", 14),\n    "body": ("Segoe UI", 13),\n    "button": ("Segoe UI", 14, "bold"),\n    "small": ("Segoe UI", 11),\n    "mono": ("Cascadia Code", 12),\n}\n\n\nclass OutputRedirector:'''

content = content.replace(old_after_colors, new_after_colors)
print("6. FONTS dict added" if "FONTS = {" in content else "6. FONTS FAILED")

# 2. Update button styling
old_button = '''            btn = ctk.CTkButton(btn_frame, text=text, anchor="w",
                                font=ctk.CTkFont(size=13),
                                fg_color="transparent",
                                hover_color=COLORS["bg_card_hover"],
                                text_color=COLORS["text"],
                                height=38, corner_radius=8,
                                command=command)'''

new_button = '''            btn = ctk.CTkButton(btn_frame, text=text, anchor="w",
                                font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
                                fg_color="transparent",
                                hover_color=COLORS["accent"],
                                text_color=COLORS["text"],
                                height=42, corner_radius=12,
                                border_width=1, border_color=COLORS["border"],
                                command=command)'''

content = content.replace(old_button, new_button)
print("2. Button styling updated" if 'corner_radius=12' in content else "2. BUTTON FAILED")

# 3. Update modes label font
old_modes_font = 'font=ctk.CTkFont(size=11, weight="bold")'
new_modes_font = 'font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")'
content = content.replace(old_modes_font, new_modes_font, 1)
print("3. Modes label font updated" if new_modes_font in content else "3. MODES FONT FAILED")

# 4. Update app title font size
old_title_font = 'font=ctk.CTkFont(size=24, weight="bold")'
new_title_font = 'font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold")'
content = content.replace(old_title_font, new_title_font)
print("4. Title font updated" if new_title_font in content else "4. TITLE FONT FAILED")

# 5. Update Watch Mode description
old_watch = '("Watch Mode", "Monitor screen & log events", self._run_watch_mode),'
new_watch = '("Watch Mode", "DLAM Autonomous Control", self._run_watch_mode),'
content = content.replace(old_watch, new_watch)
print("5. Watch Mode description updated" if new_watch in content else "5. WATCH MODE FAILED")

with open(filepath, "w", encoding="utf-8") as f:
    f.write(content)

print("\nAll modifications written to localrabbit_gui.py")
