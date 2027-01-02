from protocol import *
FIELDS=['当前对象、实物已隔离、已登记、措施生效','质量主管本人、正式签署、本轮验证、认可有效','本批正式件、覆盖全部、逐件复验、全部合格','客户书面、无条件、整批覆盖、已批准']
GUIDE='逐条读当前原件。仅分析所问主题，本件已办的明确事实优先于旧版、邻件、其他主题或附加的转述。只有口头承诺、仅签收、计划、代签、撤回、局部完成为明确反例。没有原件、无法确定现况或本次两份同效力原件说法对不上则待查。无需推测未要求的附件。'
def checklist(batch):
    return SYSTEM+GUIDE+compact(dict(zip(TASKS,FIELDS)))+'\n材料按[主题,原文]给出。'+compact(batch)+'\n每条对应四项。1原文明示已具备，0明确不满足，2未知。当前证据相互矛盾或丢失又无定论填2222，若只是明确没做则归0。只返回等长JSON二维数组，每行["四位数字字符串","能支持结论的当前连续原文片段，逐字照抄不能拼接","待查原件名称"]。例如[["1011","仓库未登记","登记簿"]]。'
def objection(batch):
    return SYSTEM+GUIDE+RULES+'\n'+compact(batch)+'\n在当前事实中找真正推翻所问条件的反证。明确另件、历史、原意见已被取代或无关计量问题不能推翻本次明确事实。只输出逐项对应的JSON数组，每行["无反证"或"有反证","当前原文中的一段连续关键引文"]。信息存疑视为有反证。'
def decode(a):
    if not isinstance(a,list)or len(a)!=3:return
    t=str(a[0])
    if not re.fullmatch('[012]{4}',t):return
    return ['缺' if '0'in t else '查' if '2'in t else '齐',a[1],a[2],t]
def control(pairs,mode):
    body='每条材料为[工单范围,主题,毫米读数,凭证列表]。范围依次是批、件、工位、版本；读数为[下限,上限,登记1,登记2,登记3,原件]。每个凭证由[范围,序号,正文]组成。取与工单范围四项全同且序号最大的记录。'
    tips='' if mode=='direct' else GUIDE+'先逐项转换到整数微米，比四个读数和边界。C只看对应原件的当下事实，独立于测量结果。逐行检查再作答。'
    scope=lambda x:[x[k]for k in ('lot','part','station','rev')]
    data=[[scope(o),TASKS[o['kind']],compact_order(o)[2],[[scope(n),n['seq'],n['text']]for n in (o['notes']if mode!='candidate'else[o['notes'][l['line']-1]])]]for o,l in pairs]
    return SYSTEM+RULES+body+tips+compact(data)+'只返回与输入等长的JSON字符串数组，逐单一个三字符代码ABC。A为任一登记或原件读数触限或越界填1否则0。B为四值不全相同填1否则0。C为所问主题结论齐/缺/查。示例["01查","11缺","00齐"]。禁止复制输入。'
def bcode(t):
    if isinstance(t,str)and re.fullmatch('[01][01][齐缺查]',t):return [int(t[0]),int(t[1]),t[2]]
def pipeline(rows):
    raw=subprocess.check_output(['node',str(H/'second.cjs')],input=('\n'.join(map(compact,rows))+'\n').encode(),timeout=60)
    out=[json.loads(t)for t in raw.splitlines()]
    assert len(out)==len(rows)
    return out