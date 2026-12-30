"""Gera a base: HDR->SDR, correção de cor, zooms, desfoque do livreto e voz tratada.
Uso: python3 base.py PASTA_DOS_VIDEOS PASTA_TEMP   (vídeos NNNN.mov)"""
import sys, os, json, subprocess as sp, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from timeline import T, FPS
SRC, OUT = sys.argv[1:3]; W, H = 1080, 1920; cv2.setNumThreads(1)
VF = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=175,format=gbrpf32le,zscale=p=bt709,"
      "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=saturation=%s:contrast=1.03:gamma=%s,colorbalance=bm=.03:rm=-.015,fps=30,format=bgr24")
LOOK = {'6624':(.90,1.06),'4537':(.90,1.05),'3355':(.86,1.06),'3359':(.90,1.12),'3370':(.84,1.08),'3988':(.92,1.10),'3361':(.94,1.06),'3360':(.88,1.10),'3986':(.94,1.08)}
def blur_booklet(im):
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    m = ((hsv[...,0]>168)|(hsv[...,0]<4)) & (hsv[...,1]>115) & (hsv[...,2]>60)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7,7)))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((61,61)))
    m[:int(H*.30)] = 0
    cs,_ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs: return im
    c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) < 2500: return im
    r = cv2.minAreaRect(c); s = max(r[1])
    r = ((r[0][0]-.10*s, r[0][1]-.12*s), (r[1][0]+.62*s, r[1][1]+.62*s), r[2])   # cobre a capa inteira
    a = np.zeros((H,W), np.float32); cv2.fillConvexPoly(a, cv2.boxPoints(r).astype(int), 1)
    a = cv2.GaussianBlur(a, (0,0), max(5, s*.03))[...,None]
    k = max(24, s*.13); q=4
    b = cv2.resize(cv2.GaussianBlur(cv2.resize(im,(W//q,H//q)),(0,0),k/q),(W,H))
    return (im*(1-a)+b*a).astype(np.uint8)
H2 = 9   # meia transição, em quadros (0,3 s de cada lado do corte)
SG = T['segs']
def folga(j):      # o primeiro corte é seco; os demais têm transição
    return (0 if j <= 1 else H2), (0 if j == 0 or j == len(SG)-1 else H2)
def io(x):
    x = min(1, max(0, x)); return 4*x**3 if x < .5 else 1-(-2*x+2)**3/2
def zoom(s, t):    # aproximação lenta e contínua, sem saltos
    zs = s['zooms']; z = zs[0][1]
    for tz, v in zs[1:]: z += (v-z)*io((t-tz+.25)/.9)
    return 1+(z-1)*.6+.0035*max(0, t-s['ss']+.3)
def seg(j):
    s = SG[j]; a, b = folga(j); n = s['frames']+a+b; ini = s['ss']-a/FPS; pre = max(0, round(-ini*FPS))   # sem sobra antes da fala: segura o 1º quadro
    enc = sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264rgb','-preset','ultrafast','-crf','8','-threads','2',f'{OUT}/x{j:02d}.mkv'],stdin=sp.PIPE)
    dec = sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',f'{max(0,ini):.4f}','-i',f"{SRC}/{s['name']}.mov",'-an','-vf',VF%LOOK[s['name']],'-frames:v',str(n),'-f','rawvideo','-'],stdout=sp.PIPE)
    last = None
    for k in range(n):
        r = b'' if 0 < k <= pre else dec.stdout.read(W*H*3)
        if len(r) == W*H*3: last = np.frombuffer(r,np.uint8).reshape(H,W,3)
        im = blur_booklet(last) if s['name'] == '3355' else last
        z = zoom(s, ini+k/FPS); fx, fy = s['focus'][0]*W, s['focus'][1]*H
        if z > 1.0003: im = cv2.warpAffine(im, np.float32([[z,0,fx-z*fx],[0,z,fy-z*fy]]), (W,H), flags=cv2.INTER_CUBIC)
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); assert enc.wait() == 0
    return j
def compor():
    enc = sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','14','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',f'{OUT}/base.mp4'],stdin=sp.PIPE)
    dec = {}; fundo = np.zeros((H,W,3),np.uint8); fundo[:] = (41,51,11)
    for f in range(T['frames']):
        at = {}
        for j, s in enumerate(SG):
            if s['kind'] != 'clip': continue
            a, b = folga(j)
            if s['f0']-a <= f < s['f0']+s['frames']+b:
                if j not in dec: dec[j] = sp.Popen(['ffmpeg','-v','error','-i',f'{OUT}/x{j:02d}.mkv','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=sp.PIPE)
                at[j] = np.frombuffer(dec[j].stdout.read(W*H*3),np.uint8).reshape(H,W,3)
        cut = next((j for j in range(2,len(SG)) if -H2 <= f-SG[j]['f0'] < H2), None)
        if cut is None: im = next(iter(at.values()), fundo)
        else:
            e = io((f-SG[cut]['f0']+H2)/(2*H2)); x = int(round(W*(1-e))); v = W*abs(io((f-SG[cut]['f0']+H2+1)/(2*H2))-e)
            im = fundo.copy(); k = int(v*.3)|1; borra = lambda i: cv2.blur(i,(k,1)) if k > 2 else i
            if cut-1 in at and x > 0:                       # imagem que sai: recua devagar e escurece
                d = int(W*.28*e); im[:, :min(x, W-d)] = (borra(at[cut-1])[:, d:d+min(x, W-d)]*(1-.45*e)).astype(np.uint8)
            if cut in at and x < W: im[:, x:] = borra(at[cut])[:, :W-x]
        enc.stdin.write(im.tobytes())
    enc.stdin.close(); assert enc.wait() == 0
def voice():
    SR=48000; buf=np.zeros(int(T['total']*SR)+SR,np.float32)
    for s in T['segs']:
        if s['kind']!='clip': continue
        d0=max(0,-s['ss'])
        af='highpass=f=85,afftdn=nr=10:nf=-38,'
        af+='acompressor=threshold=-22dB:ratio=3.5:attack=4:release=140:makeup=2,equalizer=f=3200:t=q:w=1.2:g=2,loudnorm=I=-16:TP=-2:LRA=7,'
        af+=f"afade=t=in:d=0.05,afade=t=out:st={s['dur']-d0-.12}:d=0.12"
        r=sp.run(['ffmpeg','-v','error','-ss',str(max(0,s['ss'])),'-t',str(s['dur']-d0),'-i',f"{SRC}/{s['name']}.mov",'-vn','-af',af,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True)
        x=np.frombuffer(r.stdout,np.float32); i=int((s['start']+d0)*SR); buf[i:i+len(x)]+=x
    buf[:int(T['total']*SR)].tofile(f'{OUT}/voz.f32')
if __name__=='__main__':
    voice()
    with ThreadPoolExecutor(3) as ex: list(ex.map(seg, [j for j,s in enumerate(SG) if s['kind']=='clip']))
    compor()
