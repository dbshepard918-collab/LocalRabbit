data=open('out.txt').read().strip()
lines=[data[i:i+76] for i in range(0,len(data),76)]
html='<pre style="font:14px monospace;line-height:1.6">'
for i,l in enumerate(lines):
    html+=str(i).zfill(3)+'|'+l+'\n'
html+='</pre>'
open('all.html','w').write(html)
print('done',len(lines),'lines')
