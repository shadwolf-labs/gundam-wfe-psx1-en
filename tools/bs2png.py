"""Decode a still .BS (one MDEC frame) by wrapping it in STR sectors for ffmpeg: bs2png.py W H OUTDIR FILE.BS ..."""
import sys, struct, subprocess, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths
W,H,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; os.makedirs(out,exist_ok=True)
for p in sys.argv[4:]:
    d=open(p,'rb').read(); d+=b'\0'*(-len(d)%2016); n=len(d)//2016; b=b''
    for fr in range(1,4):
        for i in range(n):
            h=struct.pack('<HHHHIIHH',0x160,0x8001,i,n,fr,len(d),W,H)+d[:8]+b'\0'*4
            s=b'\0'+b'\xff'*10+b'\0'+b'\0\2\0\2'+bytes((1,1,0x42,0))*2+h+d[i*2016:(i+1)*2016]
            b+=s.ljust(2352,b'\0')
    t=os.path.join(out,'t.str'); open(t,'wb').write(b)
    o=os.path.join(out,os.path.basename(p)+'.png')
    r=subprocess.run([paths.FFMPEG,'-v','error','-y','-f','psxstr','-i',t,'-frames:v','1',o],capture_output=True,text=True)
    print(p,struct.unpack_from('<4H',d),r.stderr[-200:])
    os.remove(t)
