const $=q=>document.querySelector(q), cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x));
const out3=x=>1-Math.pow(1-cl(x),3), io=x=>{x=cl(x);return x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2};
const back=x=>1-Math.pow(1-cl(x),4);   // entrada suave, sem efeito elástico
// entra em a, sai em b
const vis=(t,a,b,i=.35,o=.22)=>[back((t-a)/i), out3((t-a)/(i*.6))*(1-cl((t-b+o)/o))];
const show=(e,on)=>{e.style.display=on?'':'none';return on};
const S=n=>TL.segs.find(s=>s.name===n), G=(n,x)=>x-S(n).ss+S(n).start;   // instante do clipe -> instante do vídeo
const I={
 bulb:'<path d="M32 6a19 19 0 0 0-11 34c3 3 4 5 4 9h14c0-4 1-6 4-9A19 19 0 0 0 32 6Z"/><path d="M26 58h12"/><path d="M32 49V32l-6-6m6 6 6-6"/>',
 lamp:'<path d="M18 60V18a10 10 0 0 1 20 0"/><path d="M10 60h16"/><path d="M26 24h24a12 12 0 0 0-24 0Z"/><path class="ray" d="M38 34v8M27 32l-3 6M49 32l3 6"/>',
 horn:'<path d="M8 26v12h10l24 13V13L18 26Z"/><path d="M20 39l5 17h7l-4-13"/><path class="ray" d="M50 24c4 5 4 11 0 16M56 17c8 9 8 21 0 30"/>',
 heart:'<path d="M32 55C12 42 7 32 7 23a12.500 12.500 0 0 1 25-4 12.500 12.500 0 0 1 25 4c0 9-5 19-25 32Z"/>',
 down:'<path d="M32 8v46M12 36l20 20 20-20"/>', send:'<path d="M58 6 28 36M58 6 40 58 28 36 6 24Z"/>', check:'<path d="M12 34l14 14 26-30"/>',
 ball:'<circle cx="32" cy="32" r="27"/><path fill="currentColor" d="M32 21l10.500 7.600-4 12.300h-13l-4-12.300Z"/><path d="M32 21V5M42.500 28.600 57.700 24M38.500 41l9.400 13M25.500 41l-9.400 13M21.500 28.600 6.300 24"/>'};
const svg=(k,x='')=>`<svg viewBox="0 0 64 64" ${x}>${I[k]}</svg>`;
const CAT={sug:['bulb','Sugestão','Sua ideia vira melhoria','--am'],sol:['lamp','Solicitação','Iluminação, ruas e serviços','--az'],
           den:['horn','Denúncia','Zona rural e fiscalização','--co'],elo:['heart','Elogio','Reconheça um bom atendimento','--li']};
const BD=[['sol','3988'],['den','3361'],['elo','3360']];
$('#badges').innerHTML=BD.map(([k])=>{const c=CAT[k];return `<div class="badge abs"><div class="ic" style="background:var(${c[3]})">${svg(c[0])}</div><div><div class="b">${c[1]}</div><p>${c[2]}</p></div></div>`}).join('');
$('#badges').style.cssText='inset:0';
$('#arr').innerHTML=svg('down')+svg('down');
// nervuras inspiradas na cobertura do santuário que aparece na marca
const ribs=(col,o)=>`<svg class="ribs abs" viewBox="0 0 1080 1920" style="stroke:${col};stroke-width:3;opacity:${o}">${Array.from({length:19},(_,i)=>`<path data-r="${i-9}" d="M540 -160L${540+(i-9)*230} 1960"/>`).join('')}</svg>`;
const words=(s,c='w')=>s.split(' ').map(w=>w==='/'?'<br>':`<span class="${c}" style="display:inline-block;margin-right:.24em">${w}</span>`).join('');
const C={
menu:`<div class="card abs" style="background:var(--g)">${ribs('#2b7a67',.55)}
 <h1 class="abs" style="left:80px;top:300px;font-size:128px;width:940px">${words('4 formas de falar com / a Prefeitura')}</h1>
 ${Object.values(CAT).map((c,i)=>`<div class="abs row" style="left:80px;top:${800+i*190}px;display:flex;gap:40px;align-items:center"><div class="ic" style="background:var(${c[3]})">${svg(c[0])}</div><div class="b" style="font-size:100px">${c[1]}</div></div>`).join('')}</div>`,
sugestao:`<div class="card abs" style="background:var(--cr);color:var(--g)">${ribs('#0B3329',.09)}
 <div class="abs ico" style="left:80px;top:240px"><div class="ic" style="background:var(--am)">${svg('bulb')}</div></div>
 <h1 class="abs" style="left:80px;top:445px;width:940px;font-size:102px">${words('Sabe aquela ideia para aperfeiçoar o atendimento no nosso município?')}</h1>
 <div class="abs msg" style="left:80px;right:80px;top:1080px;background:#fff;border:3px solid #d9d3c0;border-radius:36px;padding:44px 48px;height:250px;font-size:56px;font-weight:700;line-height:1.2"></div>
 <div class="abs btn pill" style="left:80px;right:80px;top:1370px;background:var(--g);color:#fff;font-size:62px;padding:38px 50px;display:flex;justify-content:space-between;align-items:center"><span>Envie como sugestão</span>${svg('send','style="width:74px;height:74px;color:var(--am);overflow:visible"')}</div></div>`,
esporte:`<div class="card abs" style="background:var(--g2)">
 <svg class="abs campo" viewBox="0 0 1080 1920" style="inset:0;stroke:#fff;stroke-width:4;opacity:.22"><path pathLength="1" d="M60 -20V1940M1020 -20V1940M60 1010H1020"/><circle pathLength="1" cx="540" cy="1010" r="230"/><path pathLength="1" d="M270 -20V230H810V-20M270 1940V1690H810V1940"/></svg>
 <div class="abs ico" style="left:80px;top:340px"><div class="ic" style="background:var(--am)">${svg('ball')}</div></div>
 <h1 class="abs" style="left:80px;top:560px;width:940px;font-size:124px">${words('No esporte, a torcida também faz diferença.')}</h1>
 <div class="abs p1 pill" style="left:80px;top:1130px;background:#fff;color:var(--g);font-size:62px;padding:28px 44px 32px">Sugira um evento</div>
 <div class="abs p2 pill" style="left:80px;top:1285px;background:#fff;color:var(--g);font-size:62px;padding:28px 44px 32px">Proponha uma melhoria</div>
 <div class="abs p3 b" style="left:80px;top:1465px;font-size:70px;color:var(--am)">Mande sua ideia pra gente.</div></div>`,
final:`<div class="card abs" style="background:var(--g)">${ribs('#2b7a67',.55)}
 <img class="abs lg" src="assets/logo.png" style="left:350px;top:230px;width:380px">
 <h1 class="abs" style="left:60px;right:60px;top:740px;text-align:center;font-size:118px">${words('Sua voz constrói / a nossa cidade.')}</h1>
 <div class="abs qr" style="left:360px;top:1040px;width:360px;height:360px;background:#fff;border-radius:36px;padding:34px"><img src="assets/qr.png" style="width:292px;height:292px;image-rendering:pixelated"></div>
 <div class="abs u b" style="left:50px;right:50px;top:1450px;background:var(--am);color:var(--g);border-radius:36px;text-align:center;font-size:100px;padding:26px 0 40px">patu.eouve.com.br</div></div>`};
$('#cards').innerHTML=Object.entries(C).map(([k,h])=>`<div id="c-${k}" class="abs" style="inset:0">${h}</div>`).join('');
// legendas
let curCap=null;
const DUR=TL.total, ASK=[G('3359',8.5),G('3359',11.75)];
const askW=TL.caps.filter(c=>c.a>=ASK[0]-.1&&c.b<=ASK[1]+.2).flatMap(c=>c.w);
$('#ask .q').innerHTML=askW.map(w=>`<span>${w.t}</span>`).join(' ');
// transição: a nova cena desliza sobre a anterior (mesma curva de base.py)
const HT=.3, CUT=TL.segs.slice(2).map(s=>s.start);
const wordsIn=(root,t0,t,st=.07)=>root.querySelectorAll('.w').forEach((w,i)=>{const p=out3((t-t0-i*st)/.4);w.style.opacity=p;w.style.transform=`translateY(${(1-p)*50}px)`});
const pop=(e,t,a,dy=70)=>{const p=back((t-a)/.45);e.style.opacity=cl((t-a)/.15);e.style.transform=`translateY(${(1-p)*dy}px) scale(${.9+.1*p})`};
const ribsAt=(root,t)=>root.querySelectorAll('[data-r]').forEach(e=>{const r=+e.dataset.r;e.setAttribute('d',`M540 -160L${540+(r+Math.sin(t*.5)*.35)*230} 1960`)});
function render(t){
 const seg=TL.segs.find(s=>t<s.start+s.dur-1e-6)||TL.segs.at(-1), clip=seg.kind==='clip', u=t-seg.start;
 const perto=TL.segs.some(s=>s.kind==='clip'&&t>=s.start-.3&&t<s.start+s.dur+.3); show($('#scrim'),perto); show($('#wm'),perto&&t>=S('3359').start);
 // legenda
 const askOn=t>=ASK[0]-.05&&t<ASK[1];
 const c=clip&&!askOn?TL.caps.find(c=>t>=c.a&&t<c.b):null, cap=$('#cap');
 if(show(cap,!!c)){
  if(curCap!==c){cap.innerHTML=c.w.map(w=>`<span>${w.t}</span>`).join(' ');curCap=c}
  const p=out3((t-c.a)/.18); const up=seg.name==='3986'&&t>G('3986',5.55);
  cap.style.top=up?'1150px':'1395px'; cap.style.transform=`translateY(${(1-p)*24}px)`; cap.style.opacity=(.3+.7*p)*(CUT.includes(seg.start+seg.dur)||seg.name==='3986'?cl((seg.start+seg.dur-.05-t)/.15):1);
  [...cap.children].forEach((e,i)=>{const w=c.w[i],nx=c.w[i+1],on=t>=w.a-.04&&(!nx||t<nx.a-.04);e.style.color=on?'var(--am)':'#fff'});
 }
 {const e=$('#ask'),[p,o]=vis(t,ASK[0]-.1,ASK[1]);if(show(e,o>0&&t>=ASK[0]-.1)){e.style.opacity=o;e.style.transform=`translateY(${(1-p)*120}px)`;[...e.querySelectorAll('.q span')].forEach((s,i)=>s.style.opacity=t>=askW[i].a-.05?1:.22)}}
 {const e=$('#chips'),ts=[15.38,16.14,17.0].map(x=>G('3359',x)),end=G('3359',17.75);if(show(e,t>ts[0]&&t<end)){e.style.opacity=1-cl((t-end+.2)/.2);[...e.children].forEach((d,i)=>pop(d,t,ts[i]))}}
 {const e=$('#dem'),a=G('3359',18.5),x=G('3359',21.95),b=G('3359',22.75);if(show(e,t>a&&t<b)){const [p,o]=vis(t,a,b);e.style.opacity=o;e.style.transform=`translateY(${(1-p)*60}px)`;$('#dem i').style.width=io((t-x)/.3)*100+'%'}}
 {const e=$('#lock'),a=G('3370',3.75),b=G('3370',5.2);if(show(e,t>a&&t<b)){const [p,o]=vis(t,a,b);e.style.opacity=o;e.style.transform=`translateY(${(1-p)*80}px)`}}
 {const e=$('#cem'),a=G('3370',5.45),b=G('3370',7.55);if(show(e,t>a&&t<b)){const [p,o]=vis(t,a,b);e.style.opacity=o;e.style.transform=`translateY(${(1-p)*80}px)`;e.firstElementChild.textContent=Math.round(100*out3((t-a)/.75))+'%'}}
 BD.forEach(([k,n],i)=>{const e=$('#badges').children[i],s=S(n),a=s.start+.35,b=s.start+s.dur-.05;if(!show(e,t>a&&t<b))return;
  const p=back((t-a)/.45),m=io((t-a-3.1)/.6);e.style.opacity=cl((t-a)/.25)*cl((b-t)/.2);e.style.transform=`translate(${(1-p)*-70}px,${m*44}px) scale(${1-.4*m})`;
  e.querySelector('p').style.opacity=out3((t-a-.3)/.4)*(1-cl(m*2));
  
  const r=e.querySelector('.ray');if(r)r.style.opacity=k==='sol'?((t<G('3988',2.7))?.15:1):1});
 {const a=G('3986',5.6),e=$('#url'),on=seg.name==='3986'&&t>a;show($('#arr'),on);if(show(e,on)){pop(e,t,a,70);const f=cl((S('3986').start+7.5-t)/.2);e.style.opacity*=f;const y=Math.sin((t-a)*4)*9;$('#arr').style.opacity=cl((t-a-.25)/.3)*f;[...$('#arr').children].forEach(v=>v.style.transform=`translateY(${y}px)`)}}
 // cartelas
 const ct=CUT.find(x=>t>=x-HT-1e-6&&t<x+HT-1e-6), e=ct===undefined?0:io((t-ct+HT)/(2*HT)), X=1080*(1-e);
 for(const s of TL.segs.filter(s=>s.kind==='card')){
  const q=$('#c-'+s.name),fim=s.start+s.dur,u=t-s.start; if(!show(q,t>=s.start-HT&&t<fim+HT))continue;
  const entra=ct===s.start, sai=ct!==undefined&&Math.abs(ct-fim)<1e-3;
  q.style.zIndex=entra?2:1; q.style.transform=entra?`translateX(${X}px)`:sai?`translateX(${-302*e}px)`:'';
  q.style.clipPath=sai?`inset(0 ${Math.max(0,1080-X-302*e)}px 0 0)`:''; q.style.filter=sai?`brightness(${1-.45*e})`:'';
  ribsAt(q,t);
  if(s.name==='menu'){wordsIn(q,.2,u);q.querySelectorAll('.row').forEach((r,i)=>pop(r,u,.75+i*.28,50))}
  if(s.name==='sugestao'){pop(q.querySelector('.ico'),u,.2,40);wordsIn(q,.4,u,.12);
   const m=q.querySelector('.msg');pop(m,u,2.5,60);const f='Minha ideia para melhorar o atendimento é…',n=Math.floor(cl((u-2.9)/1.7)*f.length);m.innerHTML=f.slice(0,n)+`<i style="display:inline-block;width:5px;height:1em;vertical-align:-.15em;margin-left:4px;background:var(--am);opacity:${u%.8<.45?1:0}"></i>`;
   pop(q.querySelector('.btn'),u,3.7,60)}
  if(s.name==='esporte'){q.querySelectorAll('.campo *').forEach(e=>{e.style.strokeDasharray=1;e.style.strokeDashoffset=1-io(u/1.3)});
   pop(q.querySelector('.ico'),u,.2,40);q.querySelector('.ico svg').style.transform=`rotate(${out3(u/2.4)*180}deg)`;
   wordsIn(q,.4,u,.12);pop(q.querySelector('.p1'),u,2.2,50);pop(q.querySelector('.p2'),u,2.8,50);pop(q.querySelector('.p3'),u,3.7,50)}
  if(s.name==='final'){pop(q.querySelector('.lg'),u,.25,40);wordsIn(q,.55,u,.08);pop(q.querySelector('.qr'),u,1.1,50);pop(q.querySelector('.u'),u,1.4,50)}
 }
 const L=$('#tr'); if(show(L,ct!==undefined)){L.style.transform=`translateX(${X}px)`;L.style.opacity=Math.min(1,Math.sin(Math.PI*e)*5)}
}
window.render=render; window.ready=Promise.all([document.fonts.load('800 40px Bric'),document.fonts.load('800 40px Fig'),...[...document.images].map(i=>i.decode())]);
