"""Original score and interface sounds, synthesized at 48 kHz."""
import numpy as np
import wave
from numpy import exp,sin,pi
def score():
    sr=48000
    track=np.zeros((30*sr,2))
    rng=np.random.default_rng(9)
    def clock(d):return np.arange(round(sr*d))/sr
    def add(start,waveform,pan=0):
        i=round(start*sr)
        if i>=len(track):return
        dest=track[i:i+len(waveform)]
        dest+=waveform[:len(dest),None]*np.sqrt([1-pan,1+pan])
    def note(start,n,volume,duration=1.55,pan=0,pad=False):
        x=clock(duration);p=2*pi*440*2**((n-69)/12)*x
        if pad:
            v=(sin(p)+.41*sin(p*1.002)+.17*sin(p*2.001))*.68
            v*=np.minimum(1,x/.32)*np.minimum(1,(duration-x)/.86)
        else:
            v=sin(p+.52*sin(2*p)*exp(-5*x))+.22*sin(2.003*p)*exp(-3*x)+.07*sin(3*p)
            v*=np.minimum(1,x/.009)*exp(-4.8*x/duration)*np.minimum(1,(duration-x)/.07)
        add(start,volume*v,pan)
        if n>50 and not pad:
            add(start+.375,volume*v*.18,-pan)
            add(start+.75,volume*v*.095,pan)
    harmony=[[38,57,61,64,66],[33,52,59,61,64],[35,54,57,61,62],[31,50,57,59,62]]
    for bar,ch in enumerate([0,1,2,3,0,1,2,3,0,1,2,3,1,0]):
        b=bar*2;notes=harmony[ch]
        for j,n in enumerate(notes[1:]):
            note(b+j*.019,n,.046,3.2,(j-1.5)*.33,True)
        note(b,notes[0],.16,2.6)
        if bar<13:
            for j,k in enumerate([1,3,4,2,3,4]):
                if j in [1,4] and bar<4:continue
                note(b+[0,.25,.75,1,1.5,1.75][j],notes[k]+(12 if j in (2,4) else 0),.084 if j!=2 else .11,1.47,(-1)**j*.44)
        if 3<=bar<13:
            for off in [0,1]:
                x=clock(.32)
                add(b+off,.18*sin(2*pi*(53*x+2.7*(1-exp(-38*x))))*exp(-14*x)*np.minimum(1,500*x))
            for off in [.25,.75,1.25,1.75]:
                x=clock(.098);v=np.diff(rng.normal(size=len(x)+1))
                add(b+off,.014*v*exp(-53*x),.32)
    for j,n in enumerate([62,69,76,78]):
        note(27.18+.19*j,n,.15,3.24,.17*j-.3)
    for start in [7.41,8.32,9.43,15.25,23,25.14]:
        x=clock(.084)
        add(start,(.21*sin(2*pi*1260*x)+.1*rng.normal(size=len(x)))*exp(-127*x))
        add(start+.046,.14*sin(2*pi*820*x)*exp(-113*x))
    for j,n in enumerate([71,74,78,81,83,86]):
        note(10.25+j*.28,n,.048,.65,j*.21-.54)
    for beat in [3.67,6.13,10.2,15.5,19.4,27.18]:
        x=clock(.94)
        noise=np.convolve(rng.normal(size=len(x)),np.ones(44)/6.6,'same')
        add(beat-.54,.028*noise*sin(pi*x/.94)**3)
    track*=np.minimum(1,clock(30)[:,None]/.18)*np.minimum(1,(30-clock(30)[:,None])/1.4)
    track=.84*track/np.max(abs(track))
    with wave.open('score.wav','wb') as f:
        f.setparams((2,2,sr,0,'NONE','NONE'))
        f.writeframes((track*32767).astype('<i2').tobytes())
