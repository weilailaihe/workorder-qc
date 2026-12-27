/* All image inference on the public site is local. Only a loopback operator can opt into the gateway. */
function parseMeasure(vals,layout){
 if(!Array.isArray(vals)||vals.length!==4||![0,1,2].includes(layout))return null;
 const xs=vals.map((s,j)=>{
   const micro=layout===1&&j>1;
   if(!(micro?/^\d{1,4}$/:/^\d{1,4}\.\d{3}$/).test(String(s)))return NaN;
   return micro?+s:Math.round(+s*1000);
 });
 let [n,l,h,v]=xs;
 if(layout===0){l=n-l;h=n+h}
 if(layout===1){[v,n,l,h]=xs;l=n-l;h=n+h}
 if(!(l>0&&l<n&&n<h&&v>0))return null;
 const mm=x=>(x/1000).toFixed(3),z=Math.max(0,l-v,v-h),border=v===l||v===h;
 return {lo:mm(l),hi:mm(h),value:mm(v),delta:mm(z),out:!!z,border,kind:z?v>h?'超上限':'低于下限':border?'边界复测':'区间内',ratio:(v-n)/(v>n?h-n:n-l)};
}
if(typeof module!=='undefined')module.exports=parseMeasure;
if(typeof document!=='undefined')(()=>{
 $('goLive').onclick=()=>tab('capture');
 const ids=['R00','R04','R08','R09','R13','R17'];
 const fields=[['公称 mm','下差幅 mm','上差幅 mm','实测 mm'],['实测 mm','公称 mm','下差幅 μm','上差幅 μm'],['公称 mm','下限 mm','上限 mm','实测 mm']];
 let worker,pic=$('cardPic'),source='R00',raw=[],auto=[],trace='',idx=0,serial=0,url,cloud,kind='';
 $('smartPanel').hidden=true;
 const layout=()=>+$('layout').selectedIndex;
 function invalidate(){
   serial++;raw=[];auto=[];cloud=null;trace='';put('transcript','');put('readout','');
   $('reviewForm').hidden=$('smartPanel').hidden=true;$('agreeRow').checked=$('cloudYes').checked=false;
   put('scanInfo','图片留在本机。请确认原表格式，核对列顺序后再识别。');
 }
 $('variant').onchange=()=>{
    invalidate();const k=$('variant').selectedIndex;
    source=ids[k];pic.src=source+'.jpg';$('exampleLink').href=pic.src;
    $('layout').selectedIndex=k%3;$('cut').selectedIndex=0;$('pickNew').value='';
    if(url){URL.revokeObjectURL(url);url=null}
 };
 $('layout').onchange=$('cut').onchange=invalidate;
 $('pickNew').onchange=guard(async()=>{
   invalidate();let f=$('pickNew').files[0];
   if(!f||!['image/jpeg','image/png'].includes(f.type)||f.size>5000000)throw Error('请选择 5 MB 以内 JPEG 或 PNG');
   if(url)URL.revokeObjectURL(url);
   source='用户图片';url=URL.createObjectURL(f);pic.src=url;
   await pic.decode();
   if(pic.naturalWidth*pic.naturalHeight>16000000)throw Error('图片超过 1600 万像素，请裁剪');
   $('cut').selectedIndex=ids.some(n=>f.name===n+'.jpg')?0:1;
   let k=ids.indexOf(f.name.split('.')[0]);if(k!==-1){$('layout').selectedIndex=k%3;$('variant').selectedIndex=k}
   put('scanInfo','已读取本机图片。确认四列顺序和识别区域后开始。切换样张可还原示例。');
 });
 let pendingEngine;
 function state(msg,percent){
    put('engineInfo',msg);$('loadingBar').hidden=percent>=100;$('loadingBar').value=percent;
 }
 function progress({status,progress:p}){
   if(status==='loading tesseract core')state('载入本机识别程序…',10+Math.round(20*p));
   if(status==='initializing tesseract')state('初始化识别程序…',32+Math.round(8*p));
   if(status==='loading language traineddata')state('载入数字字库…',42+Math.round(42*p));
   if(status==='initializing api')state('准备识别…',85+Math.round(11*p));
   if(status==='recognizing text')state('正在读取图中数字…',Math.round(99*p));
 }
 function engine(){
   if(worker)return Promise.resolve(worker);
   if(!pendingEngine){
     state('首次下载约 7 MB，图片仍留在本机。',4);
     pendingEngine=initialize().catch(e=>{pendingEngine=null;state('模型加载失败，点击识别可重试。',100);throw e})
   }
   return pendingEngine;
 }
 async function initialize(){
   if(worker)return worker;
   // Download independent static files in parallel with the engine. No image data is sent.
   for(const f of ['eng.traineddata.gz','tesseract-core-lstm.wasm.js','worker.min.js']){
     fetch(f,{cache:'force-cache'}).then(r=>r.arrayBuffer()).catch(()=>{});
   }
   if(!window.Tesseract)await new Promise((yes,no)=>{
      const s=document.createElement('script');s.src='tesseract.min.js';s.onload=yes;s.onerror=no;document.head.append(s)
   });
   const abs=s=>new URL(s,location.href).href;
   const w=await Tesseract.createWorker('eng',1,{logger:progress,langPath:abs('.').replace(/\/$/,''),workerPath:abs('worker.min.js'),corePath:abs('tesseract-core-lstm.wasm.js'),workerBlobURL:false,cacheMethod:'none',errorHandler:()=>put('scanInfo','模型载入失败，请刷新重试。')});
   await w.setParameters({tessedit_char_whitelist:'0123456789.? ',tessedit_pageseg_mode:'6',preserve_interword_spaces:'1'});
   state('识别程序已就绪 · 图片仅在本机处理',100);return worker=w;
 }
 function preview(){
   const x=parseMeasure([...$('cells').querySelectorAll('input')].map(e=>e.value.trim()),layout());
   $('checkBand').classList.toggle('warn',!x||x.out||x.border);
   put('checkBand',!x?'缺项、格式或限值异常，暂停计算。请查原表。':x.kind+(x.out?' '+Math.round(+x.delta*1000)+' μm':'')+'　允许 '+x.lo+' 至 '+x.hi+' mm');
   $('to8').disabled=!x||!$('agreeRow').checked||(!x.out&&!x.border);
   return x;
 }
 function pick(i){
   idx=i;$('reviewForm').hidden=false;$('agreeRow').checked=false;
   $('readout').querySelectorAll('button').forEach((b,j)=>b.classList.toggle('sel',j===i));
   put('rowName','第 '+(i+1)+' 行 · 核对或更正');
   html('cells',fields[layout()].map((v,k)=>'<label>'+v+'<input maxlength="10" value="'+esc(String(auto[i]?.[k]??''))+'"></label>').join(''));
   preview();
 }
 function draw(){
   html('readout','<div class="pickrow">'+auto.map((a,j)=>{
     const x=parseMeasure(a,layout());
     return '<button class="'+(!x||x.out||x.border?'issue':'')+'">'+(j+1)+' · '+(!x?'待核':x.out?'超差':x.border?'触边':'范围内')+'</button>';
   }).join('')+'</div>');
   $('readout').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>pick(i));pick(0);
 }
 $('cells').oninput=()=>{$('agreeRow').checked=false;preview()};
 $('agreeRow').onchange=preview;
 $('recognize').disabled=false;put('recognize','在本机识别图片');
 const warm=()=>engine().catch(()=>{});
 for(const el of document.querySelectorAll('[data-tab="capture"],#goLive'))el.addEventListener('click',warm);
 if(!$('capture').hidden)warm();
 for(const el of document.querySelectorAll('[data-tab="capture"],#goLive')){
   for(const event of ['pointerenter','focus'])el.addEventListener(event,warm,{once:true});
 }
 $('manual4').onclick=()=>{
   invalidate();kind='人工录入';raw=[[]];auto=[[]];draw();put('rowName','手动核对 · 当前测点');
   put('scanInfo','按选定列序填写一个测点。请在原图确认四个数字与单位，本次不调用模型。');
 };
 $('recognize').onclick=guard(async()=>{
   invalidate();const v=serial;
   put('scanInfo','读取图片中，请稍候…');
   try{await pic.decode()}catch{put('scanInfo','原图加载失败，请重新选择样张或上传图片。');return}
   if(serial!==v)return;
   if(pic.naturalWidth*pic.naturalHeight>16000000){put('scanInfo','请先裁剪大图。');return}
   const free=$('cut').selectedIndex===1,c=document.createElement('canvas');
   c.width=free?Math.min(1700,pic.naturalWidth):960;
   c.height=free?Math.max(1,Math.min(2200,Math.round(pic.naturalHeight*c.width/pic.naturalWidth))):432;
   const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(0,0,c.width,c.height);
   if(free)ctx.drawImage(pic,0,0,c.width,c.height);
   else for(let i=0;i<6;i++)for(let j=0;j<4;j++){
     const sx=pic.naturalWidth/1120,sy=pic.naturalHeight/600;
     ctx.drawImage(pic,(152+j*240)*sx,(149+i*72)*sy,208*sx,62*sy,j*240+16,i*72+5,208,62);
   }
   const t=performance.now();$('recognize').disabled=true;
   put('scanInfo',worker?'正在本机识别…':'已收到识别请求，模型就绪后会自动处理。');
   try{
     const deadline=new Promise((_,no)=>setTimeout(()=>no(Error('识别超时')),45000));const a=await Promise.race([engine().then(w=>w.recognize(c)).then(r=>r.data),deadline]);
     if(serial!==v)return;
     raw=a.text.trim().split('\n').filter(Boolean).map(x=>x.trim().split(/\s+/));
     put('transcript',a.text.slice(0,2000));
     if(!raw.length||raw.length>12||(!free&&raw.length!==6)){put('scanInfo','行数不符，请查看原始识别结果，重新裁剪或补拍。');return}
     auto=raw.map(x=>x.length===4?x:[]);kind='本机 OCR';
     put('scanInfo','本机实读 '+raw.length+' 行 · '+((performance.now()-t)/1000).toFixed(2)+' 秒。行号按识别顺序，须对照原图确认。');
     $('smartPanel').hidden=!host||free;draw();
   }catch{put('scanInfo','识别未完成。请检查模型资源、图片格式或重新加载。')}
   finally{$('recognize').disabled=false;if(worker)state('识别程序已就绪 · 图片仅在本机处理',100)}
 });
 $('cloudScan').onclick=guard(async()=>{
   if(!host||!$('cloudYes').checked||!$('smartPassword').value||$('cut').selectedIndex||raw.length!==6)throw Error('需检验员确认单次上传并提供口令');
   const v=serial,c=document.createElement('canvas');c.width=1120;c.height=600;c.getContext('2d').drawImage(pic,0,0,1120,600);
   $('cloudYes').checked=false;$('cloudScan').disabled=true;put('scanInfo','正在核对，最多两次模型调用…');
   try{
     const result=await fetch('/studio-api/smart',{method:'POST',signal:AbortSignal.timeout(65000),headers:{'Content-Type':'application/json','X-Role-Key':$('smartPassword').value},body:JSON.stringify({consent:true,image:c.toDataURL('image/jpeg',.93),ocr:raw,layout:layout()})});
     const a=await result.json();if(v!==serial)return;if(!result.ok)throw Error(a.error);
     cloud=a;kind=a.extra?'主站交叉核对':'本机与主站核对';trace=[a.Q.tail,a.D?.tail].filter(Boolean).join(' / ');
     auto=a.Q.out.map((x,i)=>{let y=(a.D?.out||raw)[i];return x.map((n,j)=>String(n)===String(y?.[j])?n:'?')});
     put('transcript',JSON.stringify({本地:raw,Qwen:a.Q.out,DeepSeek:a.D?.out},null,1));
     put('scanInfo',(a.extra?'已追加 DeepSeek':'仅调用 Qwen')+' · '+trace+' · 约 '+(a.Q.cost+(a.D?.cost||0)).toFixed(5)+' 元。分歧处须查原件。');draw();
   }catch(e){if(v===serial)put('scanInfo','主站复核未完成。保留本机结果，已发请求可能计费。'+e.message)}
   finally{$('smartPassword').value='';$('cloudScan').disabled=false}
 });
 $('to8').onclick=guard(()=>{
   let x=preview();if(!x||$('to8').disabled)return;
   if(stage&&!confirm('当前工单将被替换，是否继续？'))return;
   const before=(cloud?('Q '+cloud.Q.out[idx].join('/')+' 对照 '+(cloud.D?.out||raw)[idx].join('/')):raw[idx].join(' / ')).slice(0,125),final=[...$('cells').querySelectorAll('input')].map(e=>e.value.trim()).join(' / ');
   const row={...x,name:source+(kind==='人工录入'?' · 自选测点 · ':' 第 '+(idx+1)+' 行 · 原答 ')+kind+' '+trace+' '+before+' · '+fields[layout()].join('、')+' · 人工确认 '+final};
   photo=null;calculate([row]);tab('close')
 });
 fetch('round3.json').then(r=>r.json()).then(d=>{
    const names={O:'本机 OCR',D:'DeepSeek',Q:'Qwen',DQ:'双模型核对',smart:'按需追加'};
    html('metric3','<table><tr><th>读数方法</th><th>四项全对</th><th>仍有错读</th><th>转人工</th><th>超差检出 / '+d.out+'</th><th>模型费 / 元</th></tr>'+['O','Q','D','DQ','smart'].map(k=>{
       let x=d.results[k];return '<tr><td>'+names[k]+'</td><td>'+x.good+'</td><td>'+x.bad+'</td><td>'+x.hold+'</td><td>'+x.hits+'</td><td>'+x.fee.toFixed(4)+'</td></tr>'
    }).join('')+'</table>');
    const card=d.cards.find(c=>c.id==='R44');
    html('fail3','<img alt="R44 模拟表第一行局部反光" src="R44.jpg"><div><small>R44　/　反光样张　·　M01</small><h3>两家都把 30.606 读成了 30.605</h3><p>两次回执尾号 '+esc(card.D.tail)+' 和 '+esc(card.Q.tail)+'。分类没有改变，但读数错了 1 微米。遇到反光，必须回查原件或补拍。</p><a href="https://github.com/weilailaihe/workorder-qc/blob/main/docs/bench.md">核对评测方法</a></div>');
 }).catch(()=>put('metric3','评测记录未能加载，请联网刷新。'));
})();
