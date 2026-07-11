import re

f = open('localrabbit_flet.py', 'r')
content = f.read()
f.close()

# Remove letter_spacing parameter from ft.Text() calls
# It can appear as: letter_spacing=X, or , letter_spacing=X
content = re.sub(r',\s*letter_spacing=[^,\)]+', '', content)
content = re.sub(r'letter_spacing=[^,\)]+,\s*', '', content)

# Remove any other potentially unsupported Text params
# Check for text_align issues - in flet 0.80 it might be 'text_align' vs 'alignment'

# Fix BoxShadow - ensure it uses ft.BoxShadow
content = content.replace('BoxShadow(', 'ft.BoxShadow(')
content = content.replace('ft.ft.BoxShadow(', 'ft.BoxShadow(')

f = open('localrabbit_flet.py', 'w')
f.write(content)
f.close()
print('Fixed letter_spacing and BoxShadow')
