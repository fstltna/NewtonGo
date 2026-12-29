"""Checks every compiled function in a package: the stack must balance on all
paths and exactly one value be returned.

    python3 pkg/pkgcheck.py NewtonGo.pkg [function to list ...]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkgrun import *
def check(c,name,out):
    f=c.f; code=f[sym('instructions')]; lit=f[sym('literals')]; seen={}; work=[(0,0)]; msgs=set()
    while work:
        pc,d=work.pop()
        while True:
            if pc in seen:
                if seen[pc]!=d: msgs.add('depth %d vs %d at %d'%(seen[pc],d,pc))
                break
            if pc>=len(code): msgs.add('runs off end'); break
            seen[pc]=d; o=code[pc]; q=pc+1; a,b=o>>3,o&7
            if b==7: b=code[q]<<8|code[q+1]; q+=2
            j=None; stop=False
            if a==0:
                if b==2:
                    if d!=1: msgs.add('return with depth %d'%d)
                    break
                d+={0:-1,1:1,3:1,4:0,5:-1,6:0,7:0}[b]
            elif a in(3,4,14,15): d+=1
            elif a==5: d-=b
            elif a==6: d-=b
            elif a in(7,8): d-=b+1
            elif a in(9,10): d-=b
            elif a==11: pc=b; 
            elif a in(12,13): d-=1; j=b
            elif a==16: d-=b
            elif a==17: d-=b
            elif a==18: d-=1
            elif a==19: d-=3; d+=1 if b else 0
            elif a in(20,21): d-=1
            elif a==22: d+=1
            elif a==23: d-=3; j=b
            elif a==24: d+={'aref':-1,'setaref':-2,'not':0,'newiter':-1,'length':0,'clone':0,'addarrayslot':-1,'stringer':0,'classof':0}.get(FREQ[b],-1)
            elif a==25:
                d-=2*b
                # handler addresses come from the push-constant before
                k=code[pc-2]<<8|code[pc-1] if code[pc-3]==0x27 else code[pc-1]&7
                work.append((k>>2,d))
            if d<0: msgs.add('underflow at %d'%pc); break
            if j is not None: work.append((j,d))
            if a!=11: pc=q
    if msgs: out[name]=msgs
def dis(c):
    f=c.f; code=f[sym('instructions')]; lit=f[sym('literals')]; pc=0
    N='simple ? ? push pushc call invoke send send? resend resend? br brT brF find get mkframe mkarr getpath setpath set findset incr loop freq handlers'.split()
    while pc<len(code):
        p=pc;o=code[pc];pc+=1;a,b=o>>3,o&7
        if b==7:b=code[pc]<<8|code[pc+1];pc+=2
        print(p,N[a],['pop','dup','return','self','lex','next','done','poph'][b] if a==0 else FREQ[b] if a==24 else (b,lit[b]) if a in(3,14,21) else b)
def scan(path):
    g={v:Frame({sym('mock'):v}) for v in MP.values()}; 
    pk=Package(path,g); names={}
    for v in pk.seen.values():
        if isinstance(v,Frame):
            for k,x in v.items():
                if isinstance(x,Code): names.setdefault(id(x),(k,x))
        if isinstance(v,Arr):
            for x in v:
                if isinstance(x,Code): names.setdefault(id(x),('literal',x))
    out={}
    for i,(k,x) in names.items(): check(x,(k,i),out)
    return names,out
if __name__=='__main__':
    names, out = scan(sys.argv[1])
    print(len(names), 'functions checked,', len(out), 'with stack errors')
    for k, m in out.items(): print('  ', k[0], sorted(m))
    for w in sys.argv[2:]:
        for k,x in names.values():
            if k==w: print('---',k); dis(x)
    sys.exit(1 if out else 0)
