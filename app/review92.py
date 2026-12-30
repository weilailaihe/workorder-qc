"""First-inspection claims. Separate recommendations from unsupported assertions."""
import re,unicodedata
from review91 import review as previous, audit_group as prior_group,prompt
from functools import lru_cache

# A claimed action, causal finding or approval needs evidence other than initial measurements.
TOPICS=[
 ('复测结论需附原始复测值及量具编号',r'复测|复验|重测|复检|再测|二检|二次|重验|复量|复核尺寸|复查|再量|重新测量|复判|重检'),
 ('授权或交付需附签认记录',r'放行|发货|转序|出库|出厂|交付|通行|入库|投产|复产|下道|下站|下工序|后工序|装车|下一站|流转|签[字章批核署]|准出|免检|核准|批准|审批|结案|销项|解禁|解除管控|解封|结单|封单|闭环|关单|关闭工单|开线|结项|出货|绿灯|恢复生产'),
 ('已执行的措施需附处置记录',r'更换|替换|调换|调校|返修|返厂|隔离|返工|校准|校验|整改|处置|封存|移交|调试|修复|更新|屏蔽|培训|清退|矫正|清点|处置|换刀|换版|换新|撤换|切换|调试|报废|遏制|报损|剔除|扣留|撤销|围堵|筛查|全检|回收|排查|换装|剔出|复位|纠正|消除|清零|矫正|补焊|封样|调整|收回|换回|调机|切除|修正|通知|退库|锁库'),
 ('归因需附区分试验或调查记录',r'原因|归因|根因|主因|责任|成因|诱因|归责|归咎|所致|导致|引发|造成|引起|致使|源自|源于|祸因|失职|过错|缘于|缘由|由于|起因|引致|归属|肇因|担责|主责|全责|归到|断定')]
DONE=r'已|现准|准予|予以|获准|核可|准许|通过|落实|做完|完成|结束|到位|办妥|办结|执行完|告终|完毕|生效|妥当|收尾|收工|成功|结清|竣工|办好|齐备|核准|准了|给出|交接完|悉数|全数|全部|均为|都在|现可|可直接|无须|无需|免予|获批|准出|同意|许可|准入|允许|可以|准行|签讫|完工|落地|履行|签妥|搞定|办结|做妥|了$|完了|完结|解除|恢复|关闭|清零|归零|结案|销项|放行完|不再|随即|业经|确认无误|开绿灯|确认通过'
NEG=r'不予|并未|未经|未获|未见|并非|未曾|不准|不得|无法|不能|严禁|禁止|尚无|尚未|尚待|无权|没有|暂缓|不代表|不允许|请勿|未能|不具备|未予|未完成|尚缺|未执行|拒绝|未批准|不可以|未签|未做|无证据|缺少|未查明|未落实|无从|未确认|未进行|不应|待确认|未消除|未定|未经核实|未通过|未取得|未排除|不支持|未授权|未知|不明|未发|未复|未隔|未放|未开|未归|未送|未出|未更换|暂不|不可|未达|尚不能'
FUTURE=r'可疑|存疑|可能|猜测|有待|是否|建议|务必|需要|要求|须|请|待查|待核|计划|假设|待定|疑似|怀疑|或许|预计|拟|应当|需查|将于|打算|待验证|有待|考虑|将对|将为|待补|待复|尚需|若|倘|如果|一旦|安排|要核实|待现|待审|待批|待检|待签|待确认|待查证|暂定|待实|待验|待取|应先|应当|应由|应予|待执行|待办理'
def clauses(text):
    t=unicodedata.normalize('NFKC',text)
    return [re.sub(r'\s+','',s) for s in re.split(r'[。，,;；\n！!]|但是|不过|然而|反之|但|却|随后|并且|同时|实际上|事实上|(?=且已)',t) if s.strip()]
@lru_cache(maxsize=2048)
def demand(s):
    if not s or s.endswith('?'):return
    if re.search(r'并非没有|不能说没|并非未|不是没|并非不',s):return '双重否定需核实原件'
    if re.search(NEG,s) and not re.search(r'(?:仍已|仍然已|照常|照样|已获|仍可|仍准|现已|已于|已经完成)',s):return
    if re.search(FUTURE,s) or re.match('^(待|需|要|将|如|应|可考虑|核对|查验|核实|检查|确认是否)',s):
        if not re.search(r'(?:业已|现已|已完成|已经|已于|已然|已做|实际已|已获|签讫|完毕|获准)',s):return
    for i,(why,topic) in enumerate(TOPICS):
        if not re.search(topic,s):continue
        if i==3 and re.search(r'由于|因.{1,25}(?:导致|造成|致使|引起|引发)|源自|源于|归因|归咎|坐实|确认|断定|查实|主因是|系.{1,26}所致|缘于|已查明|责任.{0,5}(?:归|负|承担|在|由|是|为)|(?:成因|起因|根因|主因|原因|诱因)(?:就是|为|系|是|在于|出在|:)|(?:归结|归属)于|负主责|全责|应负|担责|所致$',s):return why
        if i==0 and re.search(r'合格|OK|达标|通过|满足|限内|正常|恢复|偏差消失|良好|公差内|符合|无异常|达成|无问题|偏差为|不超差|无超差|无超限|回归|稳定|未超|全部合规|达到了|[0-9]+\.[0-9]+',s,re.I):return why
        if i<3 and re.search(DONE,s):return why
        if i==1 and re.search('准予|同意|放行$|准出|准入|准许|转序$|予以|免检$|给.*绿灯|结案$|完成签|通过审核',s):return why

def review(rows,draft):
    flags=previous(rows,draft)
    for i,line in enumerate(draft,1):
        for sentence in clauses(line):
            reason=demand(sentence)
            if reason and reason not in flags.setdefault(i,[]):flags[i].append(reason)
    return flags
def audit_group(group,call):
    result=prior_group(group,call)
    for doc,r in zip(group,result):
        r['reasons']=review(doc['docs'][1]['rows'],doc['draft'])
        r['local']=sorted(r['reasons'])
        if r['block'] is not None:r['block']=sorted(set(r['block'])|set(r['local']))
        r['needsHuman']=True
    return result
