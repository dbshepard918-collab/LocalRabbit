import sys
data=open('out.txt').read().strip()
mine=sys.argv[1] if len(sys.argv)>1 else open('mine.txt').read().strip()
start=int(sys.argv[2]) if len(sys.argv)>2 else 0
chunk=data[start:start+len(mine)]
if mine==chunk:
    print(f'OK len={len(mine)} start={start}')
else:
    errs=[(i,mine[i],chunk[i]) for i in range(min(len(mine),len(chunk))) if mine[i]!=chunk[i]]
    print(f'ERRORS: {len(errs)} in {len(mine)} chars at offset {start}')
    for e in errs[:20]:
        print(f'  pos {e[0]+start}: got "{e[1]}" want "{e[2]}"')
    if len(mine)!=len(chunk):
        print(f'  LENGTH MISMATCH: mine={len(mine)} expected={len(chunk)}')
