f = open('localrabbit_gui.py', 'r')
lines = f.readlines()
f.close()

# Fix line 452 (index 451) - remove 4 extra spaces of indentation
for i, line in enumerate(lines):
    if 'self.after(0, lambda msg=err_msg' in line:
        # Remove 4 extra spaces from the beginning
        lines[i] = line.replace('                    self.after', '                self.after')
        print(f"Fixed line {i+1}: {lines[i].rstrip()}")
        break

f = open('localrabbit_gui.py', 'w')
f.writelines(lines)
f.close()
print("Indentation fix applied")
