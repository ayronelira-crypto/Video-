"""Gera a base: HDR->SDR, correção de cor, zooms, desfoque do livreto e voz tratada.
Uso: python3 base.py PASTA_DOS_VIDEOS PASTA_TEMP   (vídeos NNNN.mov)"""
import sys, os, json, subprocess as sp, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from timeline import T, FPS
SRC, OUT = sys.argv[1:3]; W, H = 1080, 1920; cv2.setNumThreads(1)
VF = ("zscale=tin=arib-std-b67:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=175,format=gbrpf32le,zscale=p=bt709,"
      "tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,eq=saturation=%s:contrast=1.03:gamma=%s,colorbalance=bm=.03:rm=-.015,fps=30,format=bgr24")
LOOK = {'3355':(.86,1.06),'3359':(.90,1.12),'3370':(.84,1.08),'3988':(.92,1.10),'3361':(.94,1.06),'3360':(.88,1.10),'3986':(.94,1.08)}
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
def seg(j):
    s = T['segs'][j]; out = f'{OUT}/seg{j:02d}.mp4'; n = s['frames']
    enc = sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','14','-threads','2','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out],stdin=sp.PIPE)
    if s['kind']=='card':
        z = np.zeros((H,W,3),np.uint8); z[:] = (41,51,11)
        for _ in range(n): enc.stdin.write(z.tobytes())
    else:
        dec = sp.Popen(['ffmpeg','-v','error','-threads','2','-ss',str(s['ss']),'-i',f"{SRC}/{s['name']}.mov",'-an','-vf',VF%LOOK[s['name']],'-frames:v',str(n),'-f','rawvideo','-'],stdout=sp.PIPE)
        last=None
        for k in range(n):
            b = dec.stdout.read(W*H*3)
            if len(b)==W*H*3: last = np.frombuffer(b,np.uint8).reshape(H,W,3)
            im = last; t = s['ss']+k/FPS
            if s['name']=='3355': im = blur_booklet(im)
            zs = [z for z in s['zooms'] if z[0]<=t+1e-6] or [s['zooms'][0]]
            z = zs[-1][1]*(1+.010*max(0,t-max(zs[-1][0],s['ss']))**.9)   # avanço lento de câmera
            if z>1.0005:
                fx,fy = s['focus'][0]*W, s['focus'][1]*H
                im = cv2.warpAffine(im, np.float32([[z,0,fx-z*fx],[0,z,fy-z*fy]]), (W,H), flags=cv2.INTER_CUBIC)
            enc.stdin.write(im.tobytes())
        dec.kill()
    enc.stdin.close(); assert enc.wait()==0
    return j
def voice():
    SR=48000; buf=np.zeros(int(T['total']*SR)+SR,np.float32)
    for s in T['segs']:
        if s['kind']!='clip': continue
        af='highpass=f=85,afftdn=nr=10:nf=-38,'
        af+='acompressor=threshold=-22dB:ratio=3.5:attack=4:release=140:makeup=2,equalizer=f=3200:t=q:w=1.2:g=2,loudnorm=I=-16:TP=-2:LRA=7,'
        af+=f"afade=t=in:d=0.05,afade=t=out:st={s['dur']-.12}:d=0.12"
        r=sp.run(['ffmpeg','-v','error','-ss',str(s['ss']),'-t',str(s['dur']),'-i',f"{SRC}/{s['name']}.mov",'-vn','-af',af,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True)
        x=np.frombuffer(r.stdout,np.float32); i=int(s['start']*SR); buf[i:i+len(x)]+=x
    buf[:int(T['total']*SR)].tofile(f'{OUT}/voz.f32')
if __name__=='__main__':
    voice()
    with ThreadPoolExecutor(3) as ex:
        for j in ex.map(seg, range(len(T['segs']))): print('seg',j,flush=True)
    open(f'{OUT}/l.txt','w').write(''.join(f"file 'seg{j:02d}.mp4'\n" for j in range(len(T['segs']))))
    sp.run(['ffmpeg','-v','error','-y','-f','concat','-i',f'{OUT}/l.txt','-c','copy',f'{OUT}/base.mp4'],check=True)
