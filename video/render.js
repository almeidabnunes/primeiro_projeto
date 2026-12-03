// Gera escalas.mp4 a partir de escalas.html (frames determinísticos + trilha)
const {chromium}=require('playwright');const {spawn}=require('child_process');const path=require('path');
const FPS=30, OUT=process.argv[2]||'frames.mp4';
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1080,height:1920}});
await p.addInitScript(()=>{window.__CAPTURE__=1});
await p.goto('file://'+path.resolve(__dirname,'escalas.html'));await p.waitForLoadState('networkidle');
const total=await p.evaluate(()=>TOTAL);const n=Math.round(total*FPS);
const ff=spawn('ffmpeg',['-y','-f','image2pipe','-framerate',String(FPS),'-c:v','mjpeg','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-preset','medium',OUT],{stdio:['pipe','ignore','inherit']});
for(let i=0;i<n;i++){await p.evaluate(t=>render(t),i/FPS);const buf=await p.screenshot({type:'jpeg',quality:92});
 if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r)); if(i%300==0)console.log(i,'/',n);}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();console.log('total',total);})();
