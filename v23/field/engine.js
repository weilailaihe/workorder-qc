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

// Scope calculus. Split speech into events, identify referents, bind polarity,
// then apply a non-overridable decision to this order only. No case IDs or labels.
function obligation(o,n){
 const norm=x=>String(x??'').normalize('NFKC').toUpperCase().trim();
 const part=norm(o.part),lot=norm(o.lot),events=[];
 const groups={
  past:'历史 以前 旧版 原先 旧函 原函 前次 上版 上一版 首次 昨日 曾经',
  current:'本次 当前 现行 最终 最新 更正 本函 现已 重新 复核后',
  neighbor:'相邻 邻批 其他批 其他件 另批 另一批 上批 另件 另一件 下批 对照组',
  here:'本件 该件 本批 该批 本工件 此件 本单 当前件 本零件 本产品',
  doubt:'有无 不可知 不能核实 无从 不能确认 不能确定 需确认 需要确认 待定 未定 仍需 存异 是否 能否 不确定 存疑 不详 不明 无法 不清 模糊 难辨 待核 待确认 疑似 或许 可能 考虑 拟定 计划 传闻 若 如果 假如 一旦 未知 未核实 将于 将要 即将 明日 下月 预计 ?',
  except:'除外 除去 排除 剔除 不含 不包括 不包含 不涵盖 不属于 不在 不适用 不得 不覆盖 例外 排在范围外 不予 未获准 不涉及 不允许 以外 不适合 未涵盖 未包含 未获批 不享受 未覆盖 未包括 不再适用 排出 移除 删除 排斥 不纳入 剔出 禁止 豁除 不批准 不同意 不准',
  only:'仅 限于 只限 只 对象为 专供 适用范围为',
  stop:'中止 暂停 冻结 撤销 撤回 作废 终止 收回 暂缓 撤消 取消 吊销 停止 叫停 失去效力 失去效用 暂停执行 失效 注销 暂不生效 不再生效',
  grant:'批准 同意 准许 准予 许可 允许 放行 认可 核准 批复',
  permission:'授权 让步 许可 批准 函 批复 文件 决定 放行 特采 豁免',
  cover:'包含 适用 包括 覆盖 涵盖 纳入 列入',
  resume:'恢复 重新生效 再次生效 重签 重新批准 换发 补发 重新签发',
  absent:'缺失 遗失 缺少 缺页 缺漏 未附 没有 找不到 丢失 未提供 缺件',
  extent:'范围 数量 件数 清单 名单 附件 明细 对象 适用 效力 编号 批次 修订',
  receipt:'登记 台账 入账 入库 写入 落库 存档 保存 录入 系统 记录',
  commingle:'混放 混入 混在 同放 共用货位 混装 混存 混堆 混摆 未隔开 未分开',
  failed:'失败 不成功 未完成 未成功 退回 回滚 未保存 未登记 未录入 未落库 未入账 丢失 未写入 没有保存 没有登记 未提交 未入库 未存档 未记账 未生效',
  success:'成功 记录完整 已保存 已落库 已登记 已入账 已录入 已提交 已存档 已写入',
  physical:'隔离 封存 锁存 隔离柜 隔离区 分开存放',
  check:'复验 重检 复查 复测 检测 复检 检查',
  all:'全部 全数 所有 逐一 逐件 一一 每件 逐个 逐只',
  good:'合格 达标 通过',
  bad:'不合格 不通过 未达标 不良 判退 仍有超差 超差 不达标 未通过 异常 漏检 未合格',
  pack:'分为 分成 分别 分装 分作 分箱 分两 分组 合计 两筐 两箱 两组 两盘 两批',
  total:'共 合计 总数 整批 全批 共计 总计'
 };
 const has=(s,k)=>groups[k].split(' ').some(w=>s.includes(w));
 const idChar=c=>!!c&&('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_/.'.includes(c));
 function ids(s){
   const tokens=[];let word='';
   for(const c of s+' '){
     if(idChar(c)){word+=c;continue}
     while(word.endsWith('.'))word=word.slice(0,-1);
     if(word)tokens.push(word);
     word=''
   }
   return tokens
 }
 const hits=(s,k)=>groups[k].split(' ').flatMap(w=>{
    const out=[];let i=-1;
    while((i=s.indexOf(w,i+1))>=0){
      const left=s.slice(0,i);
      if(!['尚未','从未','没有','并未','未曾','并非','不是','未','不','无','勿'].some(p=>left.endsWith(p)))out.push(w)
    }
    return out
 });
 const emit=(state,rule,quote,detail)=>({state,rule,quote,reason:detail});
 const chunks=[];let t='';
 for(const c of norm(n.text)+'。'){
   if('。;!,?\n'.includes(c)){if(t.trim())chunks.push(t.trim()+(c==='?'?'?':''));t=''}else t+=c
 }
 let veto=null,unclear=null,active=false,certified=false,references=0;
 const competing=chunks.filter(x=>x.includes('一份')).length>1||chunks.some(x=>x.includes('两份')||x.includes('多份'));
 const linked=chunks.some(x=>has(x,'extent')||has(x,'here')||ids(x).includes(part));
 const boundary=(s,token)=>s.indexOf(token)>=0&&s.lastIndexOf('外')>s.indexOf(token);

 for(const c of chunks){
   const words=ids(c),s=c.split(' ').join('');
   const included=words.includes(part)||words.includes(lot)||has(s,'here');
   const other=words.filter(w=>w!==part&&w!==lot&&([...w].some(c=>'0123456789'.includes(c))&&[...w].some(c=>'ABCDEFGHIJKLMNOPQRSTUVWXYZ'.includes(c))||w.startsWith(part.slice(0,2))||w.startsWith(lot.slice(0,2))));
   const remote=groups.neighbor.split(' ').some(w=>s.startsWith(w))&&!included&&!has(s,'only');
   const past=has(s,'past')&&!has(s,'current');
   const current=!remote&&!past;
   const doubt=has(s,'doubt'),negative=hits(s,'except').length>0||boundary(s,'除')||has(s,'cover')&&['未','没有','不再'].some(k=>groups.cover.split(' ').some(w=>s.includes(k+w))),restrict=has(s,'only');
   const stopping=hits(s,'stop').length>0,change=has(s,'resume');
   const obj=included?'当前批件':remote?'其他对象':past?'历史':other.length?'其他编号':'该原件';
   const trace=(effect,desc)=>events.push({quote:c,object:obj,effect,reason:desc});
   function stop(effect,rule,why){
     trace(effect,why);
     if(effect==='缺')veto=emit(effect,rule,c,why);else unclear=emit(effect,rule,c,why)
   }
   if(!current){trace('略','保留历史或其他对象，不作为本次批准');continue}
   if(o.kind===3){
     if(has(s,'permission')||grantText(s))references++;
     function grantText(x){return has(x,'grant')&&!has(x,'stop')}
     const scoped=included||other.length||has(s,'here')||has(s,'extent');
     const grant=hits(s,'grant').length>0;
     const limited=restrict&&!s.includes('不仅')&&!s.includes('不只')&&!s.includes('不限定')&&!s.includes('不限')&&!s.includes('只是');
     const revoked=has(s,'stop')&&stopping;
     if(competing&&revoked){stop('查','versions','存在多份相反意见，核查有效版本');continue}
     if(limited&&!included&&!other.length&&(grant||has(s,'extent')||has(s,'neighbor')||s.includes('首')||s.includes('仅限')||s.includes('限于'))){
       stop(doubt?'查':'缺','restricted','许可附有范围或前提限制，需补查本批许可');continue
     }
     const certainNegative=negative&&(scoped||has(s,'permission')||has(s,'cover'));
     const suspended=stopping&&(included||has(s,'permission')||!other.length);
     const bounded=other.length&&!included&&(restrict||has(s,'cover')||grant);
     if(doubt&&(scoped||grant||stopping||change||has(s,'permission')||linked)||has(s,'extent')&&has(s,'absent')&&!s.includes('无附加条件')){
       stop('查','extent','授权对象、范围或状态不明确，请核对客户原件');continue
     }
     if(change&&veto){stop('查','new-version','原件先失效后又有变更，需核对最新授权及范围');continue}
     if(other.length&&!included&&negative&&!has(s,'here')){
       trace('略','排除内容指向其他编号');continue
     }
     if(certainNegative||bounded||suspended||negative&&included){
       stop('缺',suspended?'inactive':'excluded',suspended?'客户授权已停止执行，需补交当前有效许可':bounded?'许可指向其他编号，当前批件未被覆盖':'原文排除当前批件，禁止沿用整批批准');continue
     }
     if(negative&&(s.includes('除外')||s.includes('不适用')||s.includes('不在'))){
       stop('查','unknown-scope','存在范围限制，需核对所指批件');continue
     }
     if(grant){trace('证','客户意见已定位，核查是否存在后续限制')}
   }
   if(o.kind===2&&doubt&&has(s,'bad')){stop('查','test-result','实际合格情况不明确，请核实复验结论');continue}
   const qtyBefore=(word)=>{let i=s.indexOf(word)-1,digits='';while(i>=0&&'0123456789'.includes(s[i]))digits=s[i--]+digits;return digits?Number(digits):null};
   if(o.kind===2&&qtyBefore('件不合格')!==0&&hits(s,'bad').length&&!['未见','未发现','没有发现','无异常','并无','零件号','无一','未出现','无不合格','未再','不存在','未检出','不合格数为0'].some(x=>s.includes(x))){
     if(has(norm(n.current),'check')&&has(norm(n.current),'all')){
       stop(doubt||has(norm(n.current),'resume')||has(s,'past')?'查':'缺','test-result','逐件检测只能证明覆盖范围，原件还有未通过的结果');continue
     }
   }
   if(o.kind===0){
     if(has(s,'physical'))active=true;
     if(hits(s,'commingle').length&&!['不再','消除','已分开','防止','避免','无混','已纠正','未发现','并无','不存在'].some(x=>s.includes(x))){
       stop(doubt?'查':'缺','physical','实物可能仍与正常品共存，核对隔离位置与见证记录');continue
     }
     if(has(s,'receipt')){
       if(doubt){stop('查','ledger','台账是否落库不明，调取登记回执');continue}
       if(has(s,'failed')){stop(has(s,'absent')?'查':'缺','ledger','保存未完成，封存实物不能代替登记回执');continue}
       if(has(s,'success')){
          if(veto?.rule==='ledger'&&!has(s,'current'))stop('查','ledger','登记记录互相矛盾，需核实最后一次回执');
          else{if(veto?.rule==='ledger')veto=null;certified=true;trace('证','查到登记成功的说明')}
       }
     }
   }
 }
 const relevant=n.current,detail={events,rule:'',support:false};
 if(o.kind===2&&has(relevant,'total')&&has(relevant,'pack')&&has(relevant,'all')&&has(relevant,'check')){
   let num='',ns=[];
   for(const c of norm(relevant)){
     if('0123456789'.includes(c)){num+=c;continue}
     if(num&&'件根枚片只个套'.includes(c)&&num.length<=7)ns.push(Number(num));
     if(c!==' ')num=''
   }
   if(ns.length>=3&&!has(relevant,'doubt')&&!has(relevant,'bad')&&has(relevant,'good')){
     const largest=Math.max(...ns),sum=ns.reduce((a,b)=>a+b,0)-largest;
     const known=ns.indexOf(largest)===0||ns.lastIndexOf(largest)===ns.length-1;
     if(known){
       events.push({quote:relevant,object:'分组复验',effect:sum===largest?'证':'查',reason:'各组相加 '+sum+' 件，声明总数 '+largest+' 件'});
       if(sum!==largest)veto=emit(sum<largest?'缺':'查','quantity',relevant,'复验分组数量与申报总数不符');
       else detail.support=true
     }
   }
 }
 if(o.kind===0&&active&&certified&&!has(relevant,'doubt')&&!['混放','在途','未隔离','仅系统','还在','未封存'].some(x=>relevant.includes(x)))detail.support=true;
 if(o.kind===3&&references&&has(relevant,'stop')&&!hits(relevant,'stop').length&&n.positive&&!has(relevant,'doubt')&&!has(relevant,'except')&&!has(relevant,'only'))detail.support=true;
 const block=unclear||veto;
 if(block)detail.rule=block.rule;
 n.analysis=detail;
 if(block){n.block=block;n.state=block.state;n.reason=block.reason;n.negative=true}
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
 if(selected)obligation(o,selected);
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