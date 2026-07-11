d=open('temp_part1.txt').read()
for i in range(0,4864,152):
    chunk=d[i:i+152]
    print(f'{i:04d}:{chunk}')
