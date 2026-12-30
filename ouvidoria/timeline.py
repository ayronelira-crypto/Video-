"""Linha do tempo única do vídeo da Ouvidoria (30 fps): cortes, legendas e cartelas."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30
ASR = json.load(open(os.path.join(HERE, 'assets/palavras.json')))
# correções pontuais nas palavras reconhecidas: índice -> (texto, início, fim); None apaga
A = ASR
def fix(n, d):
    for i, v in d.items(): A[n][i] = v
A['3355'] = [('Agora',2.42,2.56),('eu',2.56,2.66),('vou',2.66,2.8),('mostrar',2.8,3.15),('quem',3.15,3.3),('é',3.3,3.42),('que',3.42,3.52),('manda',3.52,3.8),('aqui.',3.8,4.2)]
i = [w[0] for w in A['3359']].index
fix('3359', {i('Olha,'):('Olha,',11.95,12.6), i('direto.'):('direto,',17.0,17.47), i('Elimina'):('eliminando',17.8,18.28), i('aonde'):('onde',23.62,23.78)})
fix('3988', {0:('Vê',1.75,2.0), 3:('na',2.46,2.66)})
i = [w[0] for w in A['3361']].index
fix('3361', {i('fiscalização'):('fiscalização,',8.96,9.72), 0:('A',1.35,1.54), i('direita,'):('direta.',3.64,4.2), i('sim'):('Se',4.5,4.68), i('resiste'):('registre',9.8,10.34), i('a'):None})
i = [w[0] for w in A['3360']].index
fix('3360', {i('recebido,'):('recebido,',5.64,6.38), i('se'):('Se',4.12,4.22), i('nós,'):('nós.',13.7,13.98), i('importante,'):('importante.',15.22,15.7), i('reclamar,'):('reclamar.',3.38,3.8), i('elogiar'):('elogiar.',9.12,9.52), i('desse'):('Dê',9.88,10.12), i('então'):('Então,',16.2,16.65)})
i = [w[0] for w in A['3370']].index
A['3370'] = [('100%',5.72,6.34) if w[0]=='100' else w for w in A['3370'] if w[0] != '%']
A['3360']=[('O',)+tuple(w[1:]) if w[0]=='o' and w[1]>14 else w for w in A['3360']]
A['3370'][0] = ('A',1.55,1.76); A['3986'][0] = ('A',.85,1.06)

i = [w[0] for w in A['6624']].index
fix('6624', {i('ou'):('de',3.32,3.46)})
A['4537'][0] = ('No',1.2,1.56)

# (tipo, clipe, entrada, saída, foco do zoom, [(instante, zoom)], quebra das legendas em nº de palavras)
S = [
 ('clip','3355',2.10,4.50,(.55,.30),[(0,1.0)],[4,3,2]),
 ('clip','3359',1.50,24.55,(.50,.27),[(1.5,1.0),(5.3,1.14),(8.5,1.0),(11.8,1.18),(14.3,1.0),(17.75,1.15),(21.7,1.0),(22.8,1.2)],None),
 ('clip','3370',1.25,10.05,(.55,.30),[(1.25,1.0),(5.1,1.1),(7.6,1.0)],None),
 ('card','menu',0,3.4,None,None,None),
 ('clip','6624',-0.25,8.30,(.52,.31),[(-.25,1.0),(3.9,1.12),(6.3,1.0)],None),
 ('clip','4537',0.75,9.50,(.52,.27),[(.75,1.0),(4.7,1.12),(8.2,1.0)],None),
 ('clip','3988',1.35,11.15,(.52,.30),[(1.35,1.0),(6.0,1.12),(8.5,1.0)],None),
 ('clip','3361',0.95,11.35,(.52,.27),[(0,1.0),(4.4,1.14),(9.75,1.0)],None),
 ('clip','3360',0.80,19.55,(.50,.27),[(0,1.0),(4.05,1.13),(8.4,1.0),(11.5,1.15),(14.1,1.0),(16.0,1.12),(18.9,1.0)],None),
 ('clip','3986',0.55,8.10,(.55,.30),[(0,1.0)],None),
 ('card','final',0,5.2,None,None,None),
]
LIG=set('e a o de da na que para pra ou se em das com é uma um foi nossa nosso sua seu minha me nas como quem alguma qualquer for'.split())
def chunks(ws, sizes):
    ws=[w for w in ws if w]; out=[]
    if sizes:
        for s in sizes: out.append(ws[:s]); ws=ws[s:]
        return out
    fr=[[]]
    for w in ws:
        fr[-1].append(w)
        if w[0][-1] in '.,?!': fr.append([])
    for f_ in fr:
        if not f_: continue
        N=len(f_); L=lambda i,j: len(' '.join(w[0] for w in f_[i:j]))
        best={0:(0,[])}          # partição de menor custo: blocos parecidos, sem palavra de ligação no fim
        for j in range(1,N+1):
            c=[]
            for i in range(j):
                if L(i,j)>25 or i not in best: continue
                k=best[i][0]+(L(i,j)-19)**2/20+4+(9 if j<N and f_[j-1][0].lower() in LIG else 0)
                c.append((k,best[i][1]+[(i,j)]))
            if c: best[j]=min(c)
        out+=[f_[i:j] for i,j in best[N][1]]
    return out
f=0; segs=[]; caps=[]
for kind,n,a,b,c,z,sz in S:
    k=round((b-a)*FPS); t0=f/FPS
    segs.append(dict(kind=kind,name=n,ss=a,frames=k,f0=f,start=t0,dur=k/FPS,focus=c,zooms=z))
    if kind=='clip':
        cs=chunks(A[n],sz)
        for j,c_ in enumerate(cs):
            ws=[dict(t=w[0],a=round(max(w[1],w[2]-.8)-a+t0,3),b=round(w[2]-a+t0,3)) for w in c_]
            end=cs[j+1][0][1]-a+t0 if j+1<len(cs) else 9e9
            caps.append(dict(a=ws[0]['a']-.05,b=min(end-.05,ws[-1]['b']+.45,t0+k/FPS),w=ws,clip=n))
    f+=k
T=dict(total=f/FPS,frames=f,segs=segs,caps=caps)
json.dump(T,open(os.path.join(HERE,'assets/timeline.json'),'w'),ensure_ascii=False)
open(os.path.join(HERE,'timeline.js'),'w').write('window.TL='+json.dumps(T,ensure_ascii=False)+';\n')
if __name__=='__main__':
    print(T['total'],[(s['name'],round(s['start'],2)) for s in segs])
    for c in caps: print(f"{c['a']:.2f}-{c['b']:.2f}",' '.join(w['t'] for w in c['w']))
