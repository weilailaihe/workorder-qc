/* Additional display and report safeguards. Does not change frozen A/B/C benchmark outputs. */
function applyScope(o,x,Q){
  const flag=(row,reason)=>{x.flags.push({row,reason});if(!x.jobs.includes(reason))x.jobs.push(reason)};
  const alarm=o.alert, norm=x=>typeof x==='string'?x.trim():'';
  const validAlarm=!!alarm&&!!norm(alarm.gauge)&&Number.isSafeInteger(alarm.from)&&Number.isSafeInteger(alarm.to)&&alarm.from<=alarm.to;
  x.trace.invalidAlarm=!!alarm&&!validAlarm;
  x.jobs=x.jobs.filter(v=>!v.startsWith('复核量具影响批次'));
  let src=new Map(),included=new Set(),unknown=new Set();
  for(const line of x.lines){
    const k=line.i,r=o.rows[k-1],id=r.source;
    if(typeof id!=='string'||!id.trim()||typeof r.point!=='string'||!r.point.trim()){
      flag(k,'原始记录缺少测点或采集编号');line.error=true;
    }else if(src.has(id.trim())){
      x.lines[src.get(id.trim())-1].error=true;line.error=true;flag(k,'重复采集编号，回查全部同源行')
    }else src.set(id.trim(),k);
    if(r.repeat!=null&&r.repeat!==''){
      const a=Q.um(r.repeat,r.repeatUnit||r.unit||'mm');
      if(a===null||a<=line.lo||a>=line.hi){line.repeatBad=true;flag(k,'复测值精度不足或触限越限，调回复测原件')}
    }
    if(!alarm)continue;
    if(!validAlarm){unknown.add(k);line.unresolved=true;if(k===1)flag(k,'量具或起止时间无效，暂不排除任何行');continue}
    const gaugeKnown=typeof r.gauge==='string'&&!!r.gauge.trim();
    if(gaugeKnown&&norm(r.gauge)!==norm(alarm.gauge))continue;
    const timeKnown=Number.isSafeInteger(r.time);
    if(timeKnown&&(r.time<alarm.from||r.time>alarm.to))continue;
    if(!gaugeKnown||!timeKnown||!norm(r.lot)||!norm(r.part)){line.unresolved=true;unknown.add(k);flag(k,'量具、时间或批件信息不全，暂不能排除关联')}
    else{line.linked=true;included.add(k)}
  }
  x.trace.gaugeRows=[...included];x.trace.unknownRows=[...unknown];
  x.trace.priority=x.lines.filter(a=>a.error||a.limit||a.linked||a.unresolved||a.repeatBad).length;
  x.trace.affectedParts=new Set(x.trace.gaugeRows.map(i=>JSON.stringify([norm(o.rows[i-1].lot),norm(o.rows[i-1].part)]))).size;
  x.batches=[...new Set(x.trace.gaugeRows.map(i=>norm(o.rows[i-1].lot)))];
  if(x.batches.length)x.jobs.push('复核量具影响批次 '+x.batches.join('、'));
  if(x.lines.some(l=>l.error))x.code[1]=1;
  if(x.trace.priority)x.jobs=x.jobs.filter(s=>s!=='由有权限人员确认原件与处置范围');
  return x
}
if(typeof module!=='undefined')module.exports=applyScope;