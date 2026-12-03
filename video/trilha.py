# Trilha ambiente suave gerada por síntese (sem direitos autorais de terceiros)
import numpy as np, wave, sys
sr=44100; T=float(sys.argv[1]); out=sys.argv[2]
t=np.arange(int(sr*T))/sr
chords=[[261.63,329.63,392.00],[220.00,261.63,329.63],[174.61,220.00,261.63],[196.00,246.94,293.66]]  # C Am F G
seg=8.0; y=np.zeros_like(t)
for i in range(int(T//seg)+1):
    c=chords[i%4]; s=int(i*seg*sr); e=min(int((i+1)*seg*sr+sr*2),len(t))
    if s>=len(t): break
    tt=t[s:e]-i*seg; env=np.minimum(1,tt/2.0)*np.clip((seg+2-tt)/2.0,0,1)
    for f in c:
        for k,a in [(1,1),(2,.25),(0.5,.5)]:
            y[s:e]+=a*env*np.sin(2*np.pi*f*k*tt+0.3*np.sin(2*np.pi*0.2*tt))
# arpejo suave
for i in range(int(T/0.5)):
    c=chords[int(i*0.5//seg)%4]; f=c[i%3]*2; s=int(i*0.5*sr); e=min(s+int(sr*1.2),len(t))
    tt=t[s:e]-i*0.5; y[s:e]+=0.35*np.exp(-tt*4)*np.sin(2*np.pi*f*tt)
y/=np.abs(y).max(); fade=np.minimum(1,np.minimum(t/2,(T-t)/3)); y*=fade*0.18
d=(y*32767).astype(np.int16); st=np.stack([d,d],1)
w=wave.open(out,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(st.tobytes()); w.close()
