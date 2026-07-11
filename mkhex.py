h=open('hex.txt').read()
lines=[h[i:i+100] for i in range(0,len(h),100)]
html='<pre style="font:14px monospace;line-height:1.2">'
for i,l in enumerate(lines):
    html+=str(i).zfill(3)+'|'+l+'\n'
html+='</pre>'
open('hex.html','w').write(html)
print('done',len(lines),'lines')
