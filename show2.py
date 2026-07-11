import sys
data=open('out.txt').read().strip()
lines=[data[i:i+38] for i in range(0,len(data),38)]
s=int(sys.argv[1]) if len(sys.argv)>1 else 0
e=min(s+20,len(lines))
for i in range(s,e):
    print(str(i).zfill(3)+'|'+lines[i])
