"""Original short instrumental loops and synchronized foley. Requires numpy."""
from pathlib import Path
import sys, wave
import numpy as np

def score(name, path):
    sr = 44100
    track = np.zeros((sr*15,2))
    rng = np.random.default_rng(11)
    def note(at, f, length, volume, kind="bell", pan=0, to=None):
        n = min(round(length*sr),len(track)-round(at*sr))
        if n<=0: return
        x = np.arange(n)/sr
        w = 2*np.pi*(x*f+(x*x/length)*(to-f)/2) if to else 2*np.pi*x*f
        env = np.minimum(x*250,1)*np.clip((length-x)*28,0,1)
        if kind=="bell":
            y=(np.sin(w)+.31*np.sin(2*w)+.16*np.sin(3.01*w))*np.exp(-5*x/length)
        elif kind=="keys":
            y=(np.sin(w+.6*np.sin(2*w)*np.exp(-10*x))+.2*np.sin(w*2.003))*np.exp(-3*x/length)
        elif kind=="kick":
            y=np.sin(2*np.pi*(49*x+2.8*(1-np.exp(-47*x))))*np.exp(-17*x)
        elif kind in ["paper","hat"]:
            noise = rng.normal(size=n)
            y = (noise-np.roll(noise,1))*.45*np.exp(-7*x/length) if kind=="hat" else np.convolve(noise,np.ones(12)/8,"same")*np.sin(np.pi*x/length)**2
        else: y=(np.sin(w)+.23*np.sin(w*2))*np.exp(-2*x/length)
        start = round(at*sr)
        track[start:start+n] += (env*y*volume)[:,None]*np.array([1-pan,1+pan])
    def hz(m): return 440*2**((m-69)/12)
    beat = dict(intern=.5, compare=.625, manual=.6)[name]
    progression = dict(intern=[60,57,53,55,60,53,55,60],compare=[50,46,53,48,46,50],manual=[53,55,52,57,53,55,60])[name]
    for i,root in enumerate(progression):
        start=4*beat*i
        minor = root in [57,50,52]
        chord=[0,3 if minor else 4,7,10 if minor else 11,14]
        for j in range(8):
            at=start+beat*j/2
            if j in (0,3,6):
                note(at,hz(root-12+(7 if j==6 else 0)),beat*.85,.17,'bass')
            if j%4==0: note(at,60,.27,.23,"kick")
            if j%4==2: note(at,800,.15,.115,'hat')
            if j%2: note(at,800,.08,.063,'hat',.24)
            if name=='intern' and j in [0,3,5]:
                for m in chord[1:4]: note(at,hz(root+m),.29,.055,'keys',-.21)
            if name=='manual' and j==0:
                for k,m in enumerate(chord):
                    note(at+.055*k,hz(root+m),2.3,.065,'keys',.18*(-1)**k)
            pattern={'compare':[0,2,4,3,2,1,2,4],'manual':[2,4,-1,3,1,-1,0,2],'intern':[2,-1,4,3,-1,1,2,-1]}[name]
            m=pattern[(j+2*(i%2))%8]
            if m>=0:
                note(at,hz(root+chord[m]+(0 if name=='compare' else 12)),.45,.087,'bell',.27*(-1)**j)
    if name=='intern':
        for at in [.18,2.7,5.33,7.92,10.5,12.71,12.9]:
            note(at,260,.14,.27,'bell',-.1,930)
        for i in range(3):note(3.17+.19*i,650-120*i,.2,.19,'bass',.1,400-105*i)
        note(10.47,0,.55,.25,'paper')
    if name=='compare':
        for i in range(3):note(i*.84+.1,1080,.13,.14,'bell')
        for at in [2.6,5.12,6.62,7.64,9.17,10.43,12.06]:
            note(at,0,.42,.18,'paper')
            note(at,1000,.08,.14,'bell',.3,500)
    if name=='manual':
        for at in [.15,2.43,5.71,7.18,9.65,11.94]:
            note(at,0,.49,.3,'paper',-.15)
        note(4.78,50,.21,.48,'kick')
        note(4.78,0,.09,.35,'hat')
        note(5.98,730,.58,.13,'bass',0,100)
    for j,m in enumerate([72,76,79,84]):
        note(13.13+j*.116,hz(m),1.25,.14,'bell',.13)
    track[4401:]+=track[:-4401,::-1]*.14
    track[-sr:]*=np.linspace(1,0,sr)[:,None]
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,sr,0,"NONE","not compressed"))
        f.writeframes((np.tanh(track*1.55)*30300).astype('<i2').tobytes())

if __name__=="__main__":
    score(sys.argv[1],Path(sys.argv[2]))
