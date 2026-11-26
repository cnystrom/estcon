import sys
def dump(path, rs, start=0, n=None, cols=None):
    b=open(path,'rb').read()
    recs=[b[i:i+rs] for i in range(0,len(b),rs)]
    for i,r in enumerate(recs[start:start+(n or len(recs))], start):
        print(f"r{i:02d} "+" ".join(f"{x:02x}" for x in r))
if __name__=="__main__":
    dump(sys.argv[1], int(sys.argv[2]))
