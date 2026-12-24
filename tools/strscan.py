"""Scan raw STR files: audio streams, video frame numbers (jumps = clip boundaries), sizes.
  python -X utf8 -I tools/strscan.py FILE.STR ..."""
import sys, struct, collections, os
for p in sys.argv[1:]:
    d=open(p,'rb').read(); n=len(d)//2352
    aud=collections.Counter(); fr=[]; last=None; sizes=collections.Counter(); marks=[]; vch=collections.Counter(); nul=0
    for i in range(n):
        s=d[i*2352:(i+1)*2352]; f,c,sm,ci=s[16:20]
        if sm&0x81: marks.append((i,hex(sm)))
        if sm&4: aud[(f,c,hex(ci))]+=1; continue
        if s[24:28]!=b'\x60\x01\x01\x80': nul+=1; continue
        ch,cn,num,sz,w,h=struct.unpack_from('<HHIIHH',s,28)
        vch[(f,c)]+=1
        if ch==0:
            sizes[(w,h)]+=1; fr.append((i,num,cn))
    runs=[]; 
    for i,num,cn in fr:
        if runs and num==runs[-1][3]+1: runs[-1][3]=num; runs[-1][1]=i
        else: runs.append([i,i,num,num])
    ds=(fr[-1][0]-fr[0][0])/max(1,len(fr)-1)
    print(os.path.basename(p),'sectors',n,'sec',round(n/150,1),'frames',len(fr),'sect/frame %.2f'%ds,'video',dict(vch),'size',dict(sizes),'audio',dict(aud),'other',nul)
    print('  runs',len(runs),runs[:40]); print('  marks',len(marks),marks[:12])
