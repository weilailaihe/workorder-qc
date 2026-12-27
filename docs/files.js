/* Minimal OOXML reader for tabular numeric values, and a text-only Word report. */
const enc=new TextEncoder(),dec=new TextDecoder();
function download(data,file,type='application/octet-stream'){
 const url=URL.createObjectURL(new Blob([data],{type})),a=document.createElement('a');
 a.download=file;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
function zip(files){
 let data=[],entries=[];
 function put(a,v,n){while(n--){a.push(v&255);v>>>=8}}
 const add=(a,x)=>{for(let b of x)a.push(b)};
 for(let [name,s] of Object.entries(files)){
  let b=enc.encode(s),f=enc.encode(name),crc=-1;
  for(let c of b){crc^=c;for(let i=0;i<8;i++)crc=crc&1?(crc>>>1)^0xedb88320:crc>>>1}
  let head=[];[20,0,0,0,33].forEach(i=>put(head,i,2));[~crc,b.length,b.length].forEach(i=>put(head,i,4));put(head,f.length,2);put(head,0,2);
  put(entries,0x02014b50,4);put(entries,20,2);add(entries,head);put(entries,0,10);put(entries,data.length,4);add(entries,f);
  put(data,0x04034b50,4);add(data,head);add(data,f);add(data,b);
 }
 let start=data.length,l=Object.keys(files).length;add(data,entries);put(data,0x06054b50,4);put(data,0,4);put(data,l,2);put(data,l,2);put(data,entries.length,4);put(data,start,4);put(data,0,2);return new Uint8Array(data);
}
function word(lines){
 let para=lines.map((s,i)=>'<w:p><w:pPr><w:spacing w:after="190"/></w:pPr><w:r><w:rPr><w:rFonts w:eastAsia="微软雅黑"/><w:color w:val="'+(i?'152C41':'B41826')+'"/><w:sz w:val="'+(i?23:36)+'"/></w:rPr><w:t xml:space="preserve">'+esc(s)+'</w:t></w:r></w:p>').join('');
 download(zip({'[Content_Types].xml':'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>',
 '_rels/.rels':'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
 'word/document.xml':'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+para+'</w:body></w:document>'}),'工单智检-8D.docx');
}
async function readTable(file){
 if(!file||file.size>2000000)throw Error('请选择 2 MB 以内的检测表');
 if(file.name.toLowerCase().endsWith('.csv'))return (await file.text()).trim().split(/\r?\n/).map(x=>x.split(',').map(c=>c.trim().replace(/^"(.*)"$/,'$1')));
 let bytes=await file.arrayBuffer(),view=new DataView(bytes),u=i=>view.getUint16(i,true),v=i=>view.getUint32(i,true);
 let end=view.byteLength-22;if(end<0||v(end)!==0x06054b50||u(end+10)>400)throw Error('请使用标准 XLSX 文件');
 let xml={},budget=4500000;
 for(let i=0,o=v(end+16);i<u(end+10);i++){
  if(v(o)!==0x02014b50)throw Error('工作簿目录异常');
  let path=dec.decode(new Uint8Array(bytes,o+46,u(o+28))),entry=v(o+42),len=v(o+20),mode=u(o+10);
  o+=46+u(o+28)+u(o+30)+u(o+32);
  if(!['xl/worksheets/sheet1.xml','xl/sharedStrings.xml'].includes(path))continue;
  let buf=new Uint8Array(bytes,entry+30+u(entry+26)+u(entry+28),len),stream=new Blob([buf]).stream();
  if(mode===8)stream=stream.pipeThrough(new DecompressionStream('deflate-raw'));else if(mode!==0)throw Error('不支持此压缩格式');
  let reader=stream.getReader(),chunks=[];
  while(true){let r=await reader.read();if(r.done)break;budget-=r.value.length;if(budget<0){await reader.cancel();throw Error('内容过大')}chunks.push(r.value)}
  const source=await new Blob(chunks).text();if(/<!DOCTYPE|<!ENTITY/i.test(source))throw Error('不支持外部定义');
  xml[path]=new DOMParser().parseFromString(source,'application/xml');
 }
 let strings=Array.from(xml['xl/sharedStrings.xml']?.getElementsByTagName('si')||[],t=>t.textContent);
 let sheet=xml['xl/worksheets/sheet1.xml'];if(!sheet||sheet.querySelector('f,parsererror'))throw Error('请将第一张表的公式转为值');
 return Array.from(sheet.getElementsByTagName('row'),r=>Array.from(r.getElementsByTagName('c'),(c,i)=>{
 if(!c.getAttribute('r')?.startsWith('ABCD'[i]||'!'))throw Error('请仅使用 A 到 D 四列，不留空列');
 const t=c.getAttribute('t');if(t==='s')return strings[Number(c.textContent)];if(t==='inlineStr')return c.textContent;
 if(t&&t!=='n'&&t!=='str')throw Error('存在异常单元格');return c.textContent;
 }));
}
