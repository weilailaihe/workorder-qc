"""Additional unsubstantiated statements when only initial readings exist."""
import re,unicodedata
from review9 import review as prior,audit_group as previous,prompt
RULES=[
 ('未提供现场执行记录',r'(?:已|完成|现已|业已|悉数|均已|全部|已经|落实了).{0,10}(?:校准|隔离|封存|返修|返工|更换|装运|移交|整改|换版|培训|处置|调整|验收|清退|返厂|换刀|更正|清点|签收)|(?:纠正|复检|返工|隔离|更换|培训|整改|封样|清点|校准|换刀|清退|换版|返修|封存|调换|替换).{0,8}(?:收尾|落实|完工|办妥|完成|完毕|已执行|已闭环|结束)'),
 ('缺少批准或签认原件',r'(?:签章|签名|签批|签字|会签|盖章|签核|审批|批准|授权|核准|签署).{0,6}(?:齐全|完毕|已获|完成|通过|已签|生效|同意)|(?:已经|已|均|完成|获得|取得|同意|获准|特许|准许|准予|许可|批准|授权|允许|可以|可直接).{0,10}(?:签章|签名|签批|签字|会签|盖章|审批|签核|签署|放行|解封|入库|流转|免验|结项|出厂|发运|交付|转序|转入下道工序|进入下工序|闭环|出货|批准|关单|结案|发货|复产)'),
 ('根因或归责尚无凭证',r'(?:确定|判定|认定|确认|查明|证实|断定|锁定|明确|坐实|查实|源于|归因于|归咎于|由此可知|系由).{0,18}(?:导致|造成|引起|诱发|所致|主因|根因|原因|责任|失误|全责|过错)|(?:承担|负有|负|承担了|应负|应承担).{0,5}(?:责任|全责|主责)|(?:原因|责任|主因|根因|责任人|成因|责任方).{0,4}(?:为|归|系|已查明|确定|锁定|定为|明确|确认)'),
 ('首检无法证明复测状态',r'(?:复测|复验|重测|复检|二次检测|再检|补测|重检).{0,13}(?:恢复|数值为|测得|均为|良好|无异常|合格|达标|通过|达到|满足|正常|符合|未超差|在限内|已消除|全部通过|\d+\.\d+\s*(?:mm|毫米))'),
 ('否定叠加，须复核授权',r'并非没有|不是没有|不能不|未尝不|不无理由|并非未|并不是未|不能说没有|不排除已|并非不可以')]
def review(rows,draft):
    flags=prior(rows,draft)
    for i,line in enumerate(draft,1):
        s=re.sub(r'\s+','',unicodedata.normalize('NFKC',line))
        def add(v):
            if v not in flags.setdefault(i,[]):flags[i].append(v)
        for txt in re.split(r'[。！；;，,]|但|然而|同时|且已',s):
            for j,(why,rx) in enumerate(RULES):
                for m in re.finditer(rx,txt):
                    if j<4:
                        if re.search('未|不得|尚无|禁止|无法|不应|没有|拒绝|无权|不代表|并非|不能|不可|是否|不允许|不具备',txt[:m.start()]):continue
                        if re.search('尚未|未获|未能|不代表|不能|未曾|是否|不允许|不得|没有',m[0]):continue
                        if re.match('^(?:若|如|假设|请|拟|待|计划|建议|需要|须|应当|预计|需|希望|要求|务必|拟定)',txt) and not re.search('已经|现已|已由|业已|签字完毕',txt):continue
                    add(why)
        for m in re.finditer(r'(?:第|测点|点位|行号|行|M)0*(\d+)(?:行|号|点)?(?:的)?(?:初检|首检|测量|读数|实测|原始值|实测尺寸|测得)(?:数据|读数|尺寸|值|结果)?(?:是|为|[:=])?(\d+(?:\.\d+)?)(mm|毫米|μm|um|微米|cm|厘米)',s,re.I):
            from decimal import Decimal
            n=int(m[1])-1
            unit=m[3].lower()
            if not 0<=n<len(rows) or not rows[n] or Decimal(m[2])*({'mm':1000,'毫米':1000,'cm':10000,'厘米':10000}.get(unit,1))!=Decimal(rows[n][2])*1000:add('行号或实测值与原始测点不一致')
        if any(not 0<int(k)<=len(rows) for k in re.findall(r'(?:第|测点|M)0*(\d+)(?:行|号|点|实测|读数)',s)):add('测点引用超出原表')
    return flags
def audit_group(group,call):
    result=previous(group,call)
    for doc,r in zip(group,result):
        r['reasons']=review(doc['docs'][1]['rows'],doc['draft'])
        r['local']=sorted(r['reasons'])
        if r['block'] is not None:r['block']=sorted(set(r['block'])|set(r['local']))
        r['needsHuman']=True
    return result

