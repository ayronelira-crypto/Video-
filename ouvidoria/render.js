// Camada gráfica em PNG transparente. Uso: node render.js PASTA_SAIDA parte partes [t1,t2,...]
const {chromium}=require('playwright'),path=require('path'),fs=require('fs');
(async()=>{const [,,out,i,n,list]=process.argv;fs.mkdirSync(out,{recursive:true});
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});
await p.goto('file://'+path.join(__dirname,'index.html'));await p.evaluate(()=>window.ready);
const N=await p.evaluate(()=>TL.frames);const c=await p.context().newCDPSession(p);await c.send('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
const fr=list?list.split(',').map(x=>Math.round(x*30)):[...Array(N).keys()].filter(f=>f>=N*i/n&&f<N*(+i+1)/n);
for(const f of fr){await p.evaluate(t=>render(t),f/30);const r=await c.send('Page.captureScreenshot',{format:'png',optimizeForSpeed:true});fs.writeFileSync(path.join(out,String(f).padStart(5,'0')+'.png'),Buffer.from(r.data,'base64'))}
await b.close()})();
