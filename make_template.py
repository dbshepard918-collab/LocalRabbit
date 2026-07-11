d=open('temp_part1.txt').read()
ambig='lL10OI'
out=''.join('X' if c in ambig else c for c in d)
html='<pre style="font-size:18px;letter-spacing:2px">\n'
for i in range(64):
    html+=f'{i+1:02d} {out[i*76:(i+1)*76]}\n'
html+='</pre>'
open('template.html','w').write(html)
print('Done')
