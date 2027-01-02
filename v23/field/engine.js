/* Shared offline kernel. Evidence first, no release/rejection authority. */
'use strict';
const QC21=(()=>{
const names=['实物隔离','有效性签批','全数复验','客户让步'];
const want=['逐件隔离实物和登记原件','质量主管本次有效性签字原件','全批逐件复验与异常记录','客户无条件全批书面批准'];
const adverse=/(?:未|缺|不符|不明|非本人|不合格|无效|尚无|无法|没有|无权|不在|不承认|不予|作废|注销|撤回|撤销|撤下|收回|退审|仅系统|仅做系统|退回重签|拒绝|禁止|过期|被否决|漏检|空白|没签|保留意见|存疑|作罢|待[核签测补办验查确批定审复处完]|待.{0,9}(?:签|确认|核定)|等待|暂缓|安排中|排队|计划|口头|口头上|代填|代签|另签|转述|笼统|沿用|试制件|部分|抽样|仅抽|抽检|附带|附加条件|须经|有条件|限于|只限|仅限)/;
function splitEvidence(text){
 const raw=String(text||'').normalize('NFC');
 const boundary=/[。；;！!：:\n]+|[，,](?=(?:今|现|明确|(?:[^，。；,]{0,10})凭证(?:载|显|记)|另(?:一|有)?(?:工位|事项|产品|批次|零件)|现(?:质量|客户|主管|本批|实物)|实际|(?:[^，。；,]{0,12})(?:到现在|仍然|至今|当前|目前|本次|本轮|本件|本批)|邻[批件线站]|另一件|前次|旧版意见|上批|但|而|不过|然而|本次则|现已|现查|最新|现核|当前|最终|(?:纠正实施|变更落地|返修完成|执行新版|整改|调整|改版|换版|换线)后|结论改|随后|后经|复查发现|现改为|经查|重审|复核后|签字已))/gu;
 let last=0,segments=[];
 function add(end){
    const body=raw.slice(last,end),quote=body.trim();if(!quote)return;
    const pos=last+body.indexOf(quote);
    let tag='相关';
    const old=/^(?:前一版|上一版|前次|初审记载|原先|原工艺|未作返修|整改之前|旧版|旧稿|旧表|历史|往期|附[件录]旧|返工前|上[批次版]|昨日|昨天|此前|早班称)|(?:属早先记录|旧版记录|旧单内容|原文为|原记录作废|只适用旧版)/.test(quote);
    const side=/^(?:另(?:一|有)?(?:工位|事项|产品|批次|零件)|另一件|相邻|邻[件线批站]|隔壁|别的|其他[件线批站]|旁注|不要沿用|下批|对照组|外线|隔线|另[一条]+[线批])|所指另一|仅针对邻/.test(quote);
    if(old)tag='历史';
    if(side)tag='其他对象';
    if(/^(?:现查|现已|最新|最终|现核|而本|但本|后经|经查|重审|补充材料已替代|以本次|本次则|复核后|更正|本件最新)|(?:最后确认|最新回复|最终意见|最终结论|晚班更正)/.test(quote))tag='当前';
    segments.push({quote,start:pos,end:pos+quote.length,tag});
 }
 for(const m of raw.matchAll(boundary)){add(m.index);last=m.index+m[0].length}
 add(raw.length);
 return segments
}
// A date, a renewal and an explicit lapse have different evidentiary force.
// Consume scoped clauses only. The stored text, offsets and model quotes stay verbatim.
function validity(text){
 const clauses=text.normalize('NFKC').replace(/[\s\u200b-\u200d\ufeff]/gu,'').split(/[,。;!、\n]/u).filter(Boolean);
 const events=[],unknown='有效期、适用凭证或续签状态不明确，核对当前有效原件';
 let renewal=false,uncertain=false;
 for(const c of clauses){
   if(/^(?:旧版|上一版|历史|前次|邻批|上批|另一批|其他批|对照组)/u.test(c)&&!/(?:本函|本件|本批|现行|本次)/u.test(c))continue;
   if(/续签|展期|续期|延期|延长|重签|补签|重新签|重新批|恢复效力|重新生效|换发|补发|替代/u.test(c))renewal=true;
   const uncertainTime=/是否|可能|疑似|不确定|待核|不详|无法|不清|不知|未确认|待确认|据说|如果|一旦|假如|若|尚不能|将于|即将|快要|明日|明天|下周|下月|届时|以后|之后|之前|[?？]|并非未|并非没有|不是没|不能说/u.test(c);
   const active=/(?:尚未|未曾|并未|没有|未)(?:过期|失效|到期|作废|期满)|仍(?:然)?有效|有效期内/u.test(c);
   const rest=c.replace(/(?:尚未|未曾|并未|没有|未)(?:过期|失效|到期|作废|期满)/gu,'');
   const ended=/过期|失效|到期|作废|期满|届满|逾期|有效期已过|超过有效期|超出有效期|不再有效|无效|效力终止/u.test(rest);
   if(!active&&!ended&&!/有效期|有效[至到]|截止日期/u.test(c))continue;
   if(uncertainTime||(!ended&&!active))uncertain=true;
   if(active)events.push('active');
   if(!ended)continue;
   const other=/资质|培训|设备|校准|量具|检具|证书|其他|另[一份件批]|原函|旧函|上次|原先|曾经|不排除|否认|并非|不是|不得|不可|防止|避免|尚未|未曾|从未|并未|没有/u.test(rest);
   const scheduled=/[年月日号周]|有效期至|(?:到期|过期|届满|失效|期满)[前后时]/u.test(rest)&&!/(?:已|即日|即刻|当即|即时|现在|现已|自今日起)/u.test(rest);
   const doc=/函|凭证|本件|原件|签批|签字|签章|签名|签署|批复|批准|许可|授权|同意书|让步|有效期|回执|证明|文件|报告|本单/u.test(rest);
   if(other||scheduled||!doc)uncertain=true;
   events.push('ended');
 }
 if(uncertain||(events.includes('ended')&&(renewal||events.includes('active'))))return {state:'查',reason:unknown};
 if(events.includes('ended'))return {state:'缺',reason:'当前凭证注明已过期或失效，请补交有效原件'};
 return null
}
function blockers(text,kind){
 // Only veto an unambiguous event bound to the active scope. A second, unresolved
 // subject or competing source means review, not automatic negation.
 const s=text.normalize('NFKC').replace(/\s/g,'');
 const out=(state,reason)=>({state,reason});
 if(!s)return out('查','没有当前证据');
 const competing=/(?:相互矛盾|互相矛盾|冲突|无法裁决|无法判断|去向不明|无法辨认|效力不明)/.test(s);
 if(competing)return out('查','当前原件存在冲突或无法核实');
 const events=s.split(/[，,。；;！!]/).filter(Boolean);
 const last=events.at(-1)||'';
 const match=(kind===1&&/(?:质量主管|质量负责人|质保经理)(?:本人)?(?:已|明确|当场)?(?:拒签|拒绝签|撤销签|撤回签)/.test(s))||
  (kind===3&&/^(?:该(?:让步|批准|批复)|客户|客户已|随后|现已|后|现|已)*(?:撤销|撤回|作废|取消|失效|否决)(?:了|该|原|本次|批准|批复|让步|书面|许可|意见|单)*$/.test(last));
 if(match&&!/重签|补签|更正|重新|改为|替代|历史|一份|两份|原先|原来|后来又/.test(s))return out('缺','当前责任方明确拒绝或撤销');
 const life=validity(text);if(life)return life;
 if(kind===2){
  const pair=s.replace(/，(?:质量部|检验员|检验岗|逐件|复[验检测]|已|全数|正式件)+，/g,'，').match(/(?:共|计|全批|整批|本批)?(\d{1,8})件(?:中|内|里|，|其中){1,3}(?:仅|只有|其中)?(\d{1,8})件(?:复[测检验])?(?:合格|通过)/);
  if(pair&&+pair[1]!==+pair[2]&&!/补[验检测]|重[验检测]|更正|替代|复核后|初[测检验]|首[测检验]/.test(s))return out(+pair[1]>+pair[2]?'缺':'查','复验合格件数与声明总数不一致');
 }
 return null
}
function clearance(r){
 const n=r.selected;
 if(!n||r.ambiguous||typeof n.source!=='string'||!n.source.trim()||r.notes.filter(a=>String(a.source??'').trim()===n.source.trim()).length!==1)return {state:'查',reason:'当前原件编号、范围或时序不唯一'};
 if(n.form==='撤回')return {state:'缺',reason:'本次凭证已撤回'};
 if(n.form!=='原件'||(n.kind===1&&n.role!=='质量主管')||(n.kind===3&&n.role!=='客户'))return {state:'查',reason:'原件属性或授权角色不符'};
 return n.block
}
function arbitrate(r,x,b){
 const n=r.selected,deny=clearance(r);
 const result=(s,why,valid=true)=>({valid,code:[...r.code.slice(0,2),s],quote:valid&&n?n.text:'',reason:[why],task:want[n?.kind]||'补查本件原件',approved:false});
 if(!n||!Array.isArray(x)||x.length!==3||x[1]!==n.text||!['齐','缺','查'].includes(x[0]))return result('查','模型答复与当前原件不匹配',false);
 if(deny)return result(deny.state,deny.reason);
 if(x[0]==='缺'&&/(?:不清楚|不知道|不能确定|没法确定|无法确定|记不清|记得|说法不同|分不出|看不清|辨不出)/.test(n.text))return result('查','信息来源或范围不确定，先查直接证据');
 if(x[0]!=='齐')return result(x[0],'没有齐全结论，按原文补证或待查');
 if(r.counter){
   if(!Array.isArray(b)||b.length!==2||typeof b[0]!=='string'||b[0]!=='1111'||typeof b[1]!=='string'||b[1].trim().length<2||!n.text.includes(b[1]))return result('查','高风险凭证未通过四项复核');
   if(!n.kept.some(p=>p.quote.includes(b[1])||b[1].includes(p.quote)||p.quote.includes(b[1].replace(/[。，；]+$/,''))))return result('查','复核引用未落在当前对象');
 }
 return result('齐',r.counter?'高风险四项交叉核对通过，需人工签认':'原文已定位，需人工核实和签认')
}
function assess(text,kind){
 const parts=splitEvidence(text), kept=parts.filter(x=>x.tag==='当前'||x.tag==='相关');
 const scoped=kept.map(x=>x.quote).join('，');
 // Isolate negated expiry from the classifier's generic “未过” failure token.
 const current=scoped.replace(/(?:尚未|未曾|并未|没有|未)(?:过期|失效|到期|作废|期满)/gu,'仍在有效期内');
 const positive=[
   /(隔离|受控|单独锁存|封存|专柜|隔离柜|隔离笼)/.test(current)&&/(签|点收|在库|逐件|清点|实物|核实|点验|点数|点清|核对|登记|回执)/.test(current),
   /主管|质量负责人|质保经理|质量经理/.test(current)&&/(签|落款|署名)/.test(current)&&/(有效|复验|验证|纠正|通过意见)/.test(current),
   /(逐件|全[部数批]|每件|逐一|无一遗漏|均[已完复]|一件不落)/.test(current)&&/(复[查测验检]|再检|补验|检查|重检)/.test(current)&&/(合格|通过|符合|达标|全部在公差内|无异常)/.test(current),
   /客户|顾客|客方/.test(current)&&/书面|签/.test(current)&&/批准|批复|同意|准予|获批|认可/.test(current)&&/全批|全部|整批|整单/.test(current)&&/无条件|无附加|无保留|不附|不限/.test(current)
 ][kind];
 const opposition=current.replace(/待[^。，；]{0,10}(?:结清|已办结|全部销项|全部完成|全部闭环)|无附加条件|不附加条件|不附条件|由原先的抽检改为全数|待审隔离区|不合格品|不良品|未发现(?:不合格|异常|再发)|无(?:一)?(?:漏检|遗漏)|没有再发|无条件/g,'');
 const disqualify=adverse.test(opposition)||[
  /系统冻结|只[有是]?[标签]|已读|签收的是到货|在外|在途|已发运|在路上|装配|去向不|客户处使用|在客户待用|仍在|外协现场流转|混放|未见|才发出|通知刚发|没有确认/.test(current),
  /签的是|相邻|其他措施|会议上|补签中|意见保留|另.*措施|对象是|检验员签|结论.*空|只签/.test(current),
  /沿用|不合格|不符合|不达标|存在超差|超出|再次出现|仍有|再发[1-9]|仅.*件|只.*件|仍只覆盖|限于/.test(current),
  /只准|仅[批同]|临时|限定|有前提|待补/.test(current)
 ][kind];
 const outside=/(外发|已发运|客户处|客户待用|客户工位|承运|(?<!实)物流|未追回|未截停|在路上|外协现场|对方已收货|外仓已|供方带离|外运|到货单|在途|已送至|已出厂|已装车|外流|客户现场仍)/.test(current);
 const conflict=/冲突|相互矛盾|互相矛盾|无法核实|不一致且|无法判断|各执一词|原件丢失|去向不明|去向不清|下落不明|待查原件|无记录可查/.test(current);
 const state=!current||conflict?'查':positive&&!disqualify?'齐':disqualify||outside?'缺':'查';
 const block=blockers(scoped,kind);
 return {state:block?.state||state,block,kind,parts,kept,current,outside,positive:!!positive,negative:!!disqualify,reason:block?.reason||(state==='齐'?'关键词提示可能具备，需核实当前原件':conflict?'证据冲突，需查原件':disqualify?'原文含未执行、失效或范围限制':'直接依据不足'),approved:false}
}
function regression([type,i,k,at,text]){
 const kind={flow:0,sign:1,d6:1,whole:2}[type],r=assess(text,kind),yes=r.state==='齐';
 let answer=type==='flow'?[at,!at?'查':yes?'隔':r.outside?'外':'疑']:type==='sign'?[at,!at?'查':yes?'签':'缺']:type==='d6'?at|(yes?0:8):at|(yes?0:4);
 return {answer,focus:r.current};
}
function um(x,u='mm'){
 const f=String(x??'').trim().match(/^([+-]?)(\d{1,7})(?:\.(\d{1,6}))?$/);
 if(!f)return null;
 const scale={mm:1000,μm:1,um:1,'µm':1,in:25400,'英寸':25400}[u];
 if(!Number.isSafeInteger(scale))return null;
 const p=f[3]||'',num=BigInt(f[2]+p)*BigInt(scale),den=10n**BigInt(p.length);
 if(num%den)return null;
 return (f[1]==='-'?-1:1)*Number(num/den)
}
function inspect(o){
 if(!o||!Array.isArray(o.rows)||!Array.isArray(o.notes)||!o.rows.length||o.rows.length>50000||o.notes.length>5000)throw Error('请核对测量行和证据数量');
 for(const f of ['id','product','lot','part','station','rev'])if(typeof o[f]!=='string'||!o[f].trim())throw Error('工单标识缺失 '+f);
 if(!Number.isInteger(o.kind)||!names[o.kind])throw Error('核对主题不明');
 const flags=[],lines=[],seen=new Set(),scope=['lot','station','part','rev'],batches=new Set();
 let breach=0,conflict=0,remaining=0;
 function add(i,msg){flags.push({row:i,reason:msg})}
 for(let [ix,r] of o.rows.entries()){
    const i=ix+1,u=typeof r.unit==='string'?r.unit.trim():'',lo=um(r.min,u),hi=um(r.max,u),readings=[r.value,r.copy,r.report].map(x=>um(x,u)),e=um(r.event,r.eventUnit===undefined?u:typeof r.eventUnit==="string"?r.eventUnit.trim():"");
    const unitMissing=um('0',u)===null||r.eventUnit!==undefined&&(typeof r.eventUnit!=='string'||um('0',r.eventUnit.trim())===null)||r.repeat!=null&&r.repeat!==''&&r.repeatUnit!==undefined&&(typeof r.repeatUnit!=='string'||um('0',r.repeatUnit.trim())===null);
    if(unitMissing)add(i,'单位缺失或无法识别，暂停判定并核对原件');
    const bad=unitMissing||[...readings,lo,hi,e].includes(null)||lo>=hi||!r.source||!r.point||r.independent!==true||seen.has(r.source)||r.cal!==true;
    if(r.source)seen.add(r.source);
    let error=bad||readings.some(x=>x!==e);
    const limit=lo!==null&&hi!==null&&lo<hi&&[...readings,e].some(x=>x!==null&&(x<=lo||x>=hi));
    if(limit){breach=1;add(i,'初测触限或越限，合格复测不能抹去初测')}
    if(error){conflict=1;add(i,bad?'来源、量具、单位精度或测点待查':new Set(readings).size===1?'三份登记一致，但与采集原件不符':'读数与原件不一致')}
    if(limit||error)remaining++;
    if(o.alert && o.alert.gauge===r.gauge&&Number.isFinite(r.time)&&r.time>=o.alert.from&&r.time<=o.alert.to)batches.add(r.lot||o.lot);
    lines.push({i,lo,hi,readings,e,limit,error,unitMissing})
 }
 const notes=o.notes.map((n,i)=>{
    if(typeof n.text!=='string'||n.text.length>1500)throw Error('证据内容缺失或过长');
    const mismatch=scope.filter(x=>typeof n[x]!=='string'||n[x].trim()!==o[x].trim());
    return {i:i+1,...assess(n.text,o.kind),text:n.text,seq:n.seq,source:n.source,role:n.role,form:n.form,mismatch}
 });
 const valid=notes.filter(n=>!n.mismatch.length&&Number.isSafeInteger(n.seq)&&n.seq>=0);
 const max=valid.reduce((a,b)=>Math.max(a,b.seq),-1),top=valid.filter(n=>n.seq===max);
 const ambiguous=notes.some(n=>scope.some(x=>!String(o.notes[n.i-1][x]??'').trim())||!n.mismatch.length&&(!Number.isSafeInteger(n.seq)||n.seq<0));
 let selected=top.length===1?top[0]:null;
 let state=!selected||ambiguous||!selected.source||notes.filter(n=>n.source===selected.source).length>1?'查':selected.state;
 if(selected&&state==='齐'&&(selected.form!=='原件'||o.kind===1&&selected.role!=='质量主管'||o.kind===3&&selected.role!=='客户'))state='查';
 if(selected&&selected.form==='撤回')state='缺';
 const forced=clearance({selected,notes,ambiguous});
 if(forced)state=forced.state;
 // The offline word classifier only sorts, it cannot certify free prose.
 const semanticCue=state;
 if(state==='齐')state='查';
 const support=selected?selected.kept:[],against=notes.filter(n=>n!==selected&&n.state!==state);
 const jobs=[...new Set(flags.map(f=>f.reason))];
 if(state!=='齐')jobs.push('调取'+want[o.kind]);
 if(batches.size)jobs.push('复核量具影响批次 '+Array.from(batches).join('、'));
 if(!jobs.length)jobs.push('由有权限人员确认原件与处置范围');
 return {semanticCue,ambiguous,id:o.id,kind:names[o.kind],code:[breach,conflict,state],lines,flags,notes,selected,support,against,jobs,batches:[...batches],trace:{records:o.rows.length,checks:o.rows.length*3,priority:remaining,notes:notes.length,focus:top.length||notes.length},approved:false}
}
function svm(text,model){
 const freq=new Map(),s=text.toLowerCase().replace(/[^a-z0-9一-鿿]/g,'');
 for(let i=0;i<s.length;i++)for(let n=1;n<=3&&i+n<=s.length;n++){
  let k=s.slice(i,i+n);if(Object.hasOwn(model.v,k))freq.set(k,(freq.get(k)||0)+1)
 }
 let norm=0,y=0;
 for(const [key,v] of freq){let [idf,w]=model.v[key],x=(1+Math.log(v))*idf;norm+=x*x;y+=x*w}
 return model.b+y/Math.sqrt(norm||1)
}
function annotate(result,w){
 for(const n of result.notes){
   n.context=w?svm(n.text,w.scope):null;
   n.risk=w&&n.current?svm(n.current,w.risk):null;
   n.rank=(n===result.selected?5:0)+(n.mismatch.length?-3:0)+(n.risk||0)-(n.context||0)*.3;
 }
 result.priority=result.notes.slice().sort((a,b)=>b.rank-a.rank).map(n=>n.i);
 const sel=result.selected;
 const scopeNow=(sel?.current||'').split(/变更后|更正后|新版生效后|改版后/).at(-1);
 const counts=[...scopeNow.matchAll(/(\d+)件/g)].map(m=>Number(m[1]));
 // Reconcile only an explicit partition of the current lot. Never infer a pass from a sum.
 const partitionTokens=/分[别装]|分组|分箱|分车|分成|分两|各有|[两二三四五六七八九\d]+[袋箱筐盘托组区排线班]|[箱筐盘托组区排线班].*[箱筐盘托组区排线班]/;
 const separated=sel?.kind===2 && partitionTokens.test(scopeNow);
 const subtotal=separated && counts.length>=3 && counts.every(x=>Number.isSafeInteger(x)&&x>0) &&
   !/未做|未测|不合格|漏检|冲突|不明|抽检|返工|邻批|上批|试制|样品|超差|剩余|未过|待检|作废|豁免|未通过|重复|交叉|未检|部分|疑问|无法|矛盾/.test(scopeNow) &&
   /逐件|逐一|每件|逐个|逐只/.test(scopeNow)&&/合格|通过|达标/.test(scopeNow);
 const mentions=[...scopeNow.matchAll(/(\d+)件/g)];
 const mark=scopeNow.search(partitionTokens);
 const marker=/(?:全部|共计|共|合计|总数|整批|全批|总计|正式件|本批)\s*$/;
 const countRole=(i)=>{
   const pos=mentions.at(i).index,left=scopeNow.slice(0,pos),right=scopeNow.slice(pos+mentions.at(i)[0].length);
   if(marker.test(left)||/^\s*正式件/.test(right))return true;
   if(i===-1&&mark<mentions[0].index&&/[，。；,]\s*$/.test(left)&&/^[，, ]*(?:逐|均|每)/.test(right))return true;
   return i===0&&mark>pos&&/本批|整批|全批|正式件/.test(left+right.split(/[，,]/)[0])
 };
 const lastTotal=subtotal&&countRole(-1)&&counts.slice(0,-1).reduce((a,b)=>a+b,0)===counts.at(-1);
 const firstTotal=subtotal&&countRole(0)&&counts.slice(1).reduce((a,b)=>a+b,0)===counts[0];
 result.partitionVerified=!!(lastTotal||firstTotal);
 const sameCount=result.partitionVerified||counts.length>=2&&!separated&&counts.every(x=>x>0&&x===counts[0]);
 result.counter=!!sel&&!clearance(result)&&(/(?:拒签|作废|撤销|撤回|代签|驳回|否决|附条件|有条件|仅限(?!本件)|未签|仅抽|不合格(?!品)|未登记|未隔离|未批准|未复验|不生效|分不清|无法确认|未核实|原件缺失)/.test(scopeNow.replace(/所有条件|没有条件|无附条件|不附条件|没有附条件|未附条件|未撤销|没有撤销|未撤回|没有撤回/g,''))||counts.length>1&&!sameCount);
 result.approved=false;return result
}
function fuse(r,x,ref){
 const n=r.selected,orig=r.semanticCue||r.code[2],reason=[];
 let status=orig,valid=Array.isArray(x)&&x.length===3&&['齐','缺','查'].includes(x[0])&&typeof x[1]==='string'&&x[1].length>=2&&n&&n.text.includes(x[1])&&typeof x[2]==='string'&&x[2].length<=65;
 if(!valid){status='查';reason.push('模型缺答或原文无法定位，保留本地核算')}
 else {
   status=x[0];
   if(status==='齐'&&(r.ambiguous||n.form!=='原件'||r.kind==='有效性签批'&&n.role!=='质量主管'||r.kind==='客户让步'&&n.role!=='客户'||!n.source||r.notes.filter(a=>a.source===n.source).length!==1||!n.kept.some(a=>a.quote.includes(x[1])||x[1].includes(a.quote)))){
     status='查';reason.push('证据属性、角色或时点未通过')
   }
   if(status==='齐'&&(n.negative||r.counter||orig!=='齐')){
       if(!(Array.isArray(ref)&&ref.length===2&&ref[0]==='无反证'&&typeof ref[1]==='string'&&ref[1].length>=2&&n.text.includes(ref[1]))){status='查';reason.push('反证复核未通过或缺答')}
   }
   if(n.form==='撤回'&&status==='齐'){status='查';reason.push('意见已撤回')}
 }
 const forced=clearance(r);if(forced){status=forced.state;reason.push(forced.reason)}
 return {valid:!!valid,code:[r.code[0],r.code[1],status],quote:valid?x[1]:'',task:valid?x[2]:'补查原始签批与当前对象',reason,approved:false}
}
return {arbitrate,clearance,blockers,annotate,fuse,assess,splitEvidence,regression,inspect,um,names,want}
})();
if(typeof module!=='undefined')module.exports=QC21;