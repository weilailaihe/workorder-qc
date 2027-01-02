import fs from 'node:fs/promises';
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool';
const d=JSON.parse(await fs.readFile('baseline.json','utf8')),r=d.doc.rows,wb=Workbook.create(),start=performance.now();
const make=name=>{let s=wb.worksheets.add(name);s.showGridLines=false;return s};
const home=make('追溯对照'),m=make('测量'),move=make('流转'),items=make('批件'),tasks=make('岗位');
const rng=(s,a)=>s.getRange(a),values=(s,a,v)=>rng(s,a).values=v,form=(s,a,v)=>rng(s,a).formulas=v;
const header=(s,addr,names)=>{values(s,addr,[names]);rng(s,addr).format={fill:'#9E1E32',font:{bold:true,color:'#FFFFFF'},rowHeight:27,verticalAlignment:'center'}};
const line=(s,addr,t,fill,color)=>{rng(s,addr).merge();const first=rng(s,addr.split(':')[0]);first.values=[[t]];rng(s,addr).format={fill,font:{color,bold:true},rowHeight:29,verticalAlignment:'center'}};
line(home,'A1:F1','工单智检    /    量具异常追溯对照表                                  v23.0','#92172F','#FFFFFF');
header(home,'A3:F3',['异常量具','开始序号','截止序号','命中行','追查件','待查行']);
values(home,'A4:C4',[[d.alarms[0].gauge,d.alarms[0].from,d.alarms[0].to]]);
line(home,'A6:F6','01    按序列号清点去向     /     必须与追查件数相等','#F6E6E7','#8A1B2D');
header(home,'A7:F7',['在库','在途','客户处','返工','去向不明','差额']);
line(home,'A10:F10','02    使用说明     /     蓝色为可编辑项，黑色为计算结果','#F6E6E7','#8A1B2D');
[
'本表只核对模拟案例 G6 的单量具时窗。测量表为 10,000 行，用整数时序筛查。',
'修改第 4 行量具和时窗。测量表按批号、件号筛选命中项，另查待核项，勿将空值算作零。',
'流转表按事件序号降序合并。批件表用批号和件号匹配首条记录，仅适用一件一号、无同序冲突。',
'批件表为本案例 42 件有台账的工件。若差额非零，请补充缺少的工件并重新匹配。',
'岗位表记录每件的四个岗位。签批以最新签批原件核实。换版后由操作员逐项更新状态。',
'清单为脱敏模拟。此表不审核文本、不授权放行。登记与原件按整数微米比对。',
'来源为同包 baseline.json。完整替代方案还可使用基线脚本和模型逐单回执。'
].forEach((t,i)=>line(home,'A'+(11+i)+':F'+(11+i),t,i%2?'#FAF8F8':'#FFFFFF','#374253'));
for(const band of ['A4:F4','A8:F8'])rng(home,band).format={rowHeight:35,font:{bold:true,size:15,color:'#212932'},horizontalAlignment:'center'};
rng(home,'A4:C4').format.font={color:'#174EAD',bold:true,size:15};rng(home,'A1:F17').format.columnWidth=18;
const keys=d.stock.filter(x=>x.seq===1),id=x=>x.lot+'/'+x.part;
const legs=['stock','ship','return','repair'].flatMap(k=>d[k].map(x=>({...x,k}))).sort((a,b)=>b.seq-a.seq);
for(let [s,cols,hs,n]of [[m,'P','采集号 批件号 工位 量具 时序 下限μm 上限μm 登记一 登记二 登记三 采集值 校准有效 命中 计量异常 命中批件 首次计件',10001],[move,'E','批件号 序号 最新位置 数量 原件',legs.length+1],[items,'E','批件号 命中行数 最新去向 流转原件 签批号',43],[tasks,'H','批件号 岗位 流向 代号 期限 凭证 状态 备注',169]]){
 rng(s,'A1:'+cols+n).format.columnWidth=15;header(s,'A1:'+cols+'1',hs.split(' '));s.freezePanes.freezeRows(1);
 rng(s,'A1:B'+n).format.columnWidth=23;
}
values(move,'A2:E'+(legs.length+1),legs.map(x=>[id(x),x.seq,x.state,x.qty,x.id]));
values(m,'A2:L10001',r.map(x=>[x.source,id(x),x.station,x.gauge,x.time,...['min','max','value','copy','report','event'].map(k=>Math.round(+x[k]*1000)),+x.cal]));
const t=performance.now();
form(m,'M2:P10001',r.map((_,j)=>{
 const i=j+2;
 return ['=IF(OR(D'+i+'="",NOT(ISNUMBER(E'+i+')),B'+i+'=""),-1,IF(AND(D'+i+"='追溯对照'!$A$4,E"+i+">='追溯对照'!$B$4,E"+i+"<='追溯对照'!$C$4),1,0))",
 '=IF(OR(COUNT(F'+i+':K'+i+')<>6,L'+i+'<>1,MIN(H'+i+':K'+i+')<=F'+i+',MAX(H'+i+':K'+i+')>=G'+i+',MIN(H'+i+':K'+i+')<>MAX(H'+i+':K'+i+')),1,0)',
 '=IF(M'+i+'=1,B'+i+',"")',
 '=IF(M'+i+'=1,IF(AND(B'+i+'=B'+(i-1)+',M'+(i-1)+'=1),0,1),0)']
}));
values(items,'A2:A43',keys.map(x=>[id(x)]));values(items,'E2:E43',keys.map(x=>[d.sign.find(z=>id(z)===id(x)&&z.seq===2).id]));
const last=legs.length+1;
form(items,'B2:D43',keys.map((x,j)=>["=COUNTIF('测量'!$O$2:$O$10001,A"+(j+2)+')',...[3,5].map(col=>'=IF(B'+(j+2)+'=0,"未命中",VLOOKUP(A'+(j+2)+",'流转'!$A$2:$E$"+last+','+col+',FALSE))')]));
values(tasks,'A2:B169',keys.flatMap(x=>['检验','仓库','工艺','主管'].map(q=>[id(x),q])));
form(tasks,'C2:C169',keys.flatMap((x,j)=>Array.from({length:4},()=>["='批件'!C"+(j+2)])));
rng(tasks,'D2:H169').format={fill:'#EFF6FE',font:{color:'#174EAD'}};
form(home,'D4:F4',[["=COUNTIF('测量'!M2:M10001,1)","=SUM('测量'!P2:P10001)","=COUNTIF('测量'!M2:M10001,-1)"]]);
form(home,'A8:F8',[[...'ABCDE'.split('').map(c=>"=COUNTIF('批件'!$C$2:$C$43,"+c+'7)'),'=E4-SUM(A8:E8)']]);
const recalc=performance.now();
wb.recalculate();
const res=()=>[rng(home,'D4:F4').values[0],rng(home,'A8:F8').values[0]];
console.log('base',res());
const ms=performance.now()-recalc;
const res1=res();values(home,'C4',[[3]]);wb.recalculate();const trial=res();console.log('boundary',trial);
values(home,'C4',[[504]]);wb.recalculate();
const result={rows:res(),cutoff3:trial,first:res1,ms,buildMs:performance.now()-start,parts:rng(items,'A2:E43').values};
await fs.writeFile('excel.json',JSON.stringify(result));
console.log((await wb.inspect({kind:'region',sheetId:home.name,range:'A3:F8',maxChars:280})).ndjson);
const png=await wb.render({sheetName:home.name,range:'A1:F17',scale:1,format:'png'});await fs.writeFile('bench.png',new Uint8Array(await png.arrayBuffer()));
const xlsx=await SpreadsheetFile.exportXlsx(wb);await xlsx.save('对照.xlsx');
