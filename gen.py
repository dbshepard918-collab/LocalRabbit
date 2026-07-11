import base64  
import sys  
code_b64 = sys.argv[1]  
open("localrabbit_flet.py","w",encoding="utf-8").write(base64.b64decode(code_b64).decode("utf-8")) 
