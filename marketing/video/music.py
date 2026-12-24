# Original score, made from sine waves and filtered noise
import numpy as np, soundfile as sf, json
from scipy.signal import butter, sosfilt, fftconvolve
R=44100; T=57.0; N=int(R*T); t=np.arange(N)/R; rng=np.random.default_rng(3)
mix=np.zeros((N,2)); hz=lambda m:440*2**((m-69)/12)
def put(at,s,pan=0.0,g=1.0):
    i=int(at*R); s=s[:max(0,N-i)]; a=(pan+1)*np.pi/4
    mix[i:i+len(s),0]+=s*np.cos(a)*g; mix[i:i+len(s),1]+=s*np.sin(a)*g
def pad(m,d,g):
    x=np.arange(int(R*(d+2.5)))/R; e=np.clip(x/1.6,0,1)*np.clip((d+2.5-x)/2.5,0,1)
    for det,p in ((-.06,-.7),(.05,.7),(0,0)):
        f=hz(m+det); s=sum(np.sin(2*np.pi*f*k*x+k*det*20)/k**1.9 for k in range(1,6)); yield s*e*g,p
def bell(m,d=2.6):
    x=np.arange(int(R*d))/R; f=hz(m); return (np.sin(2*np.pi*f*x)+.35*np.sin(2*np.pi*f*2.76*x)*np.exp(-x*6)+.2*np.sin(2*np.pi*f*2*x))*np.exp(-x*2.6)*np.clip(x*200,0,1)
B=60/88*4 # one bar
prog=[[38,57,61,64,66],[35,54,57,62,66],[43,55,59,62,66],[45,57,59,64,69]]
bars=int(T/B)+1
for b in range(bars):
    c=prog[b%4]; at=b*B
    for j,m in enumerate(c):
        for s,p in pad(m,B,.050 if j else .085): put(at,s,p)
    # Notes that enter with the places and carry the pace through the models
    if at>16.0 and at<51:
        for q in range(8):
            m=c[1:][[0,2,1,3,2,1,3,2][q]]+12; put(at+q*B/8,bell(m),[-.5,.4][q%2],.050 if at<32 else .062)
    if 32<at<50:
        for q in range(4):
            x=np.arange(int(R*.28))/R; put(at+q*B/4,np.sin(2*np.pi*(46*x+14*(1-np.exp(-x*30))/30*2.2))*np.exp(-x*15),0,.32)
        for q in range(8):
            x=np.arange(int(R*.05))/R; put(at+(q+.5)*B/8,np.diff(rng.normal(size=len(x)+1))*np.exp(-x*110),.3,.020)
def band(n,lo,hi): return sosfilt(butter(2,[lo,hi],btype='band',fs=R,output='sos'),rng.normal(size=n))
# The sea, loud at the start, on the shore and at the end
sea=np.interp(t,[0,.6,5,6.5,16,17.2,21.5,23,49.5,51.5,56],[0,1,.8,.12,.1,1,.8,.12,.05,.9,.7])
wave=.45+.55*np.sin(2*np.pi*t/6.5-1.2)**2
for ch,(a,b) in enumerate(((180,1500),(200,1700))): mix[:,ch]+=band(N,a,b)*sea*wave*.085
stream=np.interp(t,[26.5,27.5,31.5,32.6],[0,1,1,0]); mix+=np.stack([band(N,700,4200),band(N,800,4600)],1)*stream[:,None]*.022
def riser(end,d=1.3,g=.07):
    n=int(R*d); x=np.linspace(0,1,n); put(end-d,band(n,900,7000)*x**3,0,g)
def hit(at,g=.55):
    x=np.arange(int(R*2.2))/R; put(at,np.sin(2*np.pi*(38*x+3.2*(1-np.exp(-x*12))))*np.exp(-x*2.4),0,g); put(at,bell(74,4)+bell(81,4)*.6,0,.06)
C=json.load(open("cuts.json"))
for at in C["rise"]: riser(at)
for at in C["hit"]: hit(at)
for i,at in enumerate(C["ping"]): put(at,bell([74,78,81,85,86,90][i%6]),[-.5,0,.5,.5,0,-.5][i%6],.12)
n=int(R*2.8); ir=np.random.default_rng(1).normal(size=(n,2))*np.exp(-np.arange(n)/R*2.6)[:,None]; ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(mix[:,c],ir[:,c])[:N] for c in (0,1)],1); mix=mix*.75+wet*.42
# Voices on top; the music leans back while someone speaks
vox=np.zeros(N)
for k,at in C["voice"].items():
    s,r=sf.read(k+".wav"); s=np.interp(np.arange(int(len(s)*R/r))*r/R,np.arange(len(s)),s); s*=.11/np.sqrt((s[np.abs(s)>.02]**2).mean())
    i=int(at*R); vox[i:i+len(s)]+=s[:N-i]
env=np.convolve(np.abs(vox),np.ones(R//8)/(R//8),'same'); env=np.clip(env/.05,0,1); w=R//5; env=np.convolve(env,np.ones(w)/w,'same')
mix/=np.abs(mix).max(); room=fftconvolve(vox,ir[:,0]*.10)[:N]
out=mix*.50*(1-.62*env)[:,None]+(vox+room)[:,None]*1.55
out*=np.interp(t,[0,.25,54.2,56.6],[0,1,1,0])[:,None]; out=np.tanh(out*1.25)*.88
sf.write("audio.wav",out,R); print("peak",np.abs(out).max(),"rms dB",20*np.log10(np.sqrt((out**2).mean())))
