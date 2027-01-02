'use strict';
const C=require('./chain'),Q=require('./engine');
const rl=require('readline').createInterface({input:process.stdin});
rl.on('line',line=>{
 const d=JSON.parse(line),s=C.analyze(d),r=Q.inspect(d.doc);
 console.log(JSON.stringify({
  hits:s.hits,unknown:s.doubts,missing:s.exception,ids:s.items.map(p=>p.id).sort(),excluded:s.excluded.map(p=>p.id).sort(),
  locations:s.items.map(p=>[p.id,p.place,p.blocked]).sort((a,b)=>a[0]<b[0]?-1:1),
  alerts:r.lines.filter(l=>l.limit).map(l=>l.i),suspect:r.lines.filter(l=>l.error).map(l=>l.i),approved:s.approved
 }))
})
