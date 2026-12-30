"""Trilha original sintetizada, efeitos e mixagem com a voz (a música baixa sob a fala).
Uso: python3 trilha.py PASTA_TEMP"""
import sys, numpy as np, subprocess as sp
from scipy import signal
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from timeline import T
D=sys.argv[1]; SR=48000; N=int(T['total']*SR); rng=np.random.default_rng(3)
st={s['name']:s for s in T['segs']}; at=lambda n,x:x-st[n]['ss']+st[n]['start']
M=np.zeros((N+SR*4,2)); X=np.zeros_like(M)
def put(B,s,t,g=1,p=0):
    i=int(t*SR)
    if 0<=i<N: s=s[:len(B)-i]; B[i:i+len(s),0]+=s*g*np.sqrt((1-p)/2)*1.4; B[i:i+len(s),1]+=s*g*np.sqrt((1+p)/2)*1.4
tt=lambda d:np.arange(int(d*SR))/SR
hz=lambda n:440*2**((n-69)/12)
flt=lambda x,f,k:signal.sosfilt(signal.butter(2,f,k,fs=SR,output='sos'),x)
def mar(n,d=.7): t=tt(d);f=hz(n);return (np.sin(2*np.pi*f*t)*np.exp(-t*6)+.35*np.sin(2*np.pi*4*f*t)*np.exp(-t*22))*np.minimum(1,t/.002)
def pad(n,d): t=tt(d);f=hz(n);x=sum(signal.sawtooth(2*np.pi*f*r*t+k) for k,r in enumerate((.997,1,1.003)))/3;return flt(x,1100,'low')*np.minimum(1,t/.35)*np.clip((d-t)/.4,0,1)
def bas(n,d): t=tt(d);f=hz(n);return np.tanh(1.6*np.sin(2*np.pi*f*t))*np.minimum(1,t/.006)*np.clip((d-t)/.06,0,1)
def kick(): t=tt(.35);return np.sin(2*np.pi*np.cumsum(48+95*np.exp(-t*35))/SR)*np.exp(-t*10)
def clap(): t=tt(.22);return flt(rng.standard_normal(len(t)),[1000,4200],'band')*(np.exp(-t*28)+.7*np.exp(-np.abs(t-.012)*300))*.6
def shk(): t=tt(.06);return flt(rng.standard_normal(len(t)),7500,'high')*np.exp(-t*70)
def whoosh(d=.75): t=tt(d);n=rng.standard_normal(len(t));e=np.sin(np.pi*t/d)**2;return (flt(n,[500,1600],'band')*(1-t/d)+flt(n,[1800,6000],'band')*t/d)*e
def ding(n=84): t=tt(1.4);f=hz(n);return (np.sin(2*np.pi*f*t)+.4*np.sin(2*np.pi*2.76*f*t)*np.exp(-t*8))*np.exp(-t*4.5)*np.minimum(1,t/.002)
def popf(): t=tt(.12);return np.sin(2*np.pi*np.cumsum(420+700*t/.12)/SR)*np.exp(-t*26)
def boom(): t=tt(1.6);return np.tanh(2*np.sin(2*np.pi*np.cumsum(38+60*np.exp(-t*14))/SR))*np.exp(-t*2.8)
B=60/106; t0=st['3359']['start']; end=T['total']
pr=[(48,[60,64,67,71]),(43,[59,62,67,69]),(45,[60,64,69,72]),(41,[60,65,69,72])]
mel=[76,None,79,None,76,74,None,72, 74,None,71,None,74,79,None,None, 76,None,81,None,79,76,None,74, 72,None,69,72,None,74,None,None]
b=0
while t0+b*B<end-1.6:
    t=t0+b*B; bar=b//4; root,ch=pr[bar%4]; full=bar>=4
    if b%4==0:
        for i,n in enumerate(ch): put(M,pad(n,4*B+.3),t,.055,(-.6,.6,-.3,.3)[i])
    if full:
        put(M,kick(),t,.42 if b%2==0 else .16); put(M,bas(root-12,B*.9),t,.17 if b%2==0 else .1); put(M,bas(root-12,B*.4),t+B*.5,.08)
        if b%2: put(M,clap(),t,.2)
    for k in range(4): put(M,shk(),t+k*B/4,(.05,.02,.04,.02)[k]*(1 if full else .5),.4)
    for k in range(2):
        put(M,mar(ch[(b*2+k)%4]),t+k*B/2,.13,-.35)
        m=mel[(b%16)*2+k]
        if m and (bar//4)%2==1: put(M,mar(m,.9),t+k*B/2,.13,.3)
    b+=1
for i,n in enumerate((48,55,60,64,67,72)): put(M,mar(n+12,1.8),t0+b*B+i*.03,.16); put(M,pad(n,1.8),t0+b*B,.05)
# abertura: tensão grave até a resposta
t=tt(3.9); put(X,flt(signal.sawtooth(2*np.pi*55*t)+signal.sawtooth(2*np.pi*55.4*t),300,'low')*(t/3.9)**1.2*np.clip((3.9-t)/.05,0,1),0,.13)
put(X,boom(),2.62,.55); put(X,ding(79),t0+.02,.10)
for s in T['segs'][2:]: put(X,whoosh(),s['start']-.42,.42)
for n,x in (('3359',15.38),('3359',16.14),('3359',17.0),('3359',8.45),('3359',18.55),('3370',3.8)): put(X,popf(),at(n,x),.22)
put(X,whoosh(.3),at('3359',21.92),.4)
for i in range(4): put(X,popf(),st['menu']['start']+.78+i*.28,.26); put(X,mar(72+(0,4,7,12)[i]),st['menu']['start']+.78+i*.28,.12)
for n in ('3988','3361','3360'): put(X,ding(81),st[n]['start']+.4,.07)
s=st['sugestao']['start']; put(X,ding(88),s+.75,.13); put(X,popf(),s+2.55,.22); put(X,popf(),s+3.75,.22); put(X,whoosh(.6),s+5.6,.4)
for k in range(17): put(X,shk(),s+2.9+k*.1,.10*(.7+.3*rng.random()))
s=st['esporte']['start']
for k in range(4): put(X,kick(),s+(k+.5)*np.pi/3.4,.5*np.exp(-k*.5))
for d in (2.25,2.95,3.85): put(X,popf(),s+d,.22)
put(X,ding(84),at('3986',5.62),.14); put(X,ding(91),at('3986',5.78),.12); put(X,ding(84),st['final']['start']+1.45,.12)
v=np.fromfile(f'{D}/voz.f32',np.float32)[:N]; v=np.pad(v,(0,N-len(v)))
e=uniform_filter1d(maximum_filter1d(np.abs(v)[::48],350),220); duck=np.interp(np.arange(N)/48,np.arange(len(e)),1-.68*np.clip(e/.06,0,1))
mix=v[:,None]*1.0+M[:N]*duck[:,None]*.80+X[:N]*.8
mix[-int(.8*SR):]*=np.linspace(1,0,int(.8*SR))[:,None]
mix.astype(np.float32).tofile(f'{D}/mix.f32')
sp.run(['ffmpeg','-v','error','-y','-f','f32le','-ar','48000','-ac','2','-i',f'{D}/mix.f32','-af','alimiter=limit=0.9,loudnorm=I=-14:TP=-1.2:LRA=11','-ar','48000',f'{D}/mix.wav'],check=True)
r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
i,j=int(30*SR),int(34*SR);print('voz',r(v[i:j]),'musica sob a voz',r(M[i:j]*duck[i:j,None]*.8),'musica na cartela',r((M[:N]*duck[:,None]*.8)[int(41*SR):int(45*SR)]))
