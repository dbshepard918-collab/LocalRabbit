d=open('temp_part1.txt').read()
lines_17_32=[d[i*76:(i+1)*76] for i in range(16,32)]
for i,l in enumerate(lines_17_32):
    a=l[:19]
    b=l[19:38]
    c=l[38:57]
    d2=l[57:76]
    print(f'{i+17:02d}A:{a}')
    print(f'{i+17:02d}B:{b}')
    print(f'{i+17:02d}C:{c}')
    print(f'{i+17:02d}D:{d2}')
