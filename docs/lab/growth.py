import sys; sys.path.insert(0,'/workspace/esterian-conquest/estcon')
from estcon.formats import *
S='/workspace/esterian-conquest/lab/snaps/'
def series(pfx, base, n=8):
    out=[]
    for s in [base]+[f'{pfx}-y{i}' for i in range(1,n+1)]:
        try: P=read_records(S+s+'/PLANETS.DAT',Planet)
        except Exception: break
        if not P: break
        p=P[12]; out.append((s,p.production,p.stored,P[13].stored))
    return out
if __name__=="__main__":
    for row in series(sys.argv[1], sys.argv[2]): print(row)
