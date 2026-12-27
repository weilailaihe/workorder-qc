const {createWorker}=require(process.cwd()+'/node_modules/tesseract.js'),fs=require('fs');
(async()=>{
 const w=await createWorker('eng',1,{langPath:process.cwd()+'/node_modules/@tesseract.js-data/eng/4.0.0_best_int',cacheMethod:'none'});
 await w.setParameters({tessedit_char_whitelist:'0123456789.? ',tessedit_pageseg_mode:'6',preserve_interword_spaces:'1'});
 let data=[];
 for(let i=0;i<72;i++){
   let id='R'+String(i).padStart(2,'0'),t=Date.now();
   let r=(await w.recognize('tile/'+id+'.png')).data;
   let out=r.text.trim().split('\n').map(v=>v.trim().split(/\s+/));
   data.push({id,ms:Date.now()-t,out,confidence:r.confidence});
   if(i===0) console.log(out);
 }
 fs.writeFileSync('ocr.json',JSON.stringify(data));
 await w.terminate();
})();
