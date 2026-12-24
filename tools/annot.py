"""Annotate work/exe.asm: lui+addiu/lw/sw targets, strings, function starts, callers. -> work/exe_a.asm"""
import re,struct
d=open('work/disc1/SLPS_008.15','rb').read()[0x800:]; T=0x80040000
def cs(a):
    o=a-T
    if 0<=o<len(d):
        e=d.find(b'\0',o); s=d[o:e]
        if 3<len(s)<80 and all(32<=c<127 or c in(9,10) for c in s): return repr(s.decode())
    return ''
L=[l.rstrip('\n') for l in open('work/exe.asm')]
calls={}
for l in L:
    m=re.match(r'(\w{8}) \w{8}  jal 0x(\w+)',l)
    if m: calls.setdefault(int(m[2],16),[]).append(m[1])
hi={}; out=[]
for l in L:
    a,w=l.split()[:2]; w=int(w,16); A=int(a,16); op=w>>26; rs=w>>21&31; rt=w>>16&31; im=w&0xffff; sx=im-0x10000 if im&0x8000 else im
    n=''
    if op==15: hi[rt]=im<<16
    elif op in(9,13,32,33,35,36,37,40,41,43) and rs in hi:
        v=(hi[rs]+(sx if op!=13 else im))&0xffffffff; n=f'   ; {v:08x} {cs(v)}'
        if op in(9,13): hi[rt]=v
        elif op<40: hi.pop(rt,None)
    elif op==0 and (w>>11&31) in hi: hi.pop(w>>11&31)
    if A in calls: out.append(f'\n==== FUN {a} callers {" ".join(calls[A][:14])}'); 
    out.append(l+n)
open('work/exe_a.asm','w').write('\n'.join(out))
