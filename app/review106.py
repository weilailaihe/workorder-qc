"""Clause-local evidence with independent polarity and per-row roles."""

import re
from review105 import clauses as previous, core_analyze, core_audit, prompt, intent, claim
from summary106 import cross_section
from context106 import explicit
from facts106 import Measurements, normalize, SET, ACTION_STATE, DELTA, LIST, STATE

WAIT = r'(?:尚未|未|没|还没|没有|暂未|未曾|尚无|暂缺|无|未获|尚未获得|未得到|等|待)'
NEXT = r'(?:转序|流转|转入下道工序|往下转序|放行|交付|出货|结案|关闭|计合格)'
ACT = r'(?:复查|验证|复测|复检|独立复测|隔离|处置|评审|复验|测量|审核|检验|签字|审批|调查)'
STOP = re.compile(
    rf'(?:(?:本件|该件|本单|整件|该批|整批|本批|{LIST}|亦|也|仍|现|暂|先|并|再|尚|都|均|一律|不允许){{0,4}})(?:{WAIT}(?:先|重新)?{ACT}(?:结果|数据|凭证|报告|记录|结论)?(?:之前|前|时)?(?:仍|也|均|都|一律)?)?(?:不允许|不得|不许|不同意|不予|未|不|禁止|不能|严禁)(?:现在|直接|就|据此|擅自|先|提前|作为合格品|判为|随意)?{NEXT}(?:整件|整批|本批|产品|本件|报告)?'
)
PENDING = re.compile(
    rf'(?:本次|目前|现|尚|也|仍|还|暂|当前|现在|暂时|本件|本单|均|本批|现场){{0,4}}{WAIT}(?:客户|顾客|用户|新的|正式|有效|书面|主管|批准|完整|独立|原始|工艺|验证|签字|复查|重测|复测|复检|复验|签核|检验|复核|检测|通过|反馈|数据|记录|结果|结论|回复|报告|回执|凭证|确认|意见){{1,6}}'
)
PROPOSAL = re.compile(
    rf'(?:拟|计划|请|暂|暂时|建议|应|待|需|须|先|等|再|安排|对|拟对|申请|排|待安排|均|都|并|涉及部位|的|本件|零件|部位|样件|工件|产品|型材|相关|该件|本批|全部|原地|留置|标识|超差点|触限点|越限点|隔离|{LIST}){{1,13}}(?:隔离|复测|复验|复检|重测|隔离复测|隔离并复测|隔离并申请复测)'
)


def status(n, t):
    if n in (3, 4, 5, 6, 7, 8) and re.fullmatch(
        r'(?:目前|现|尚|仍|暂时|现在|还|暂|本次){0,3}(?:没有|未|没|还没|尚无|没看到|没见到|尚未见到|未见|未收到|没有取得|尚缺|尚待|待|等|等待|需|还需|需要)(?:更换后的|调整后的|独立|检验|原因|整改|质量部|主管|签核|批准|复查|与|和|验证|确认|分析|复测|复验|报告|记录|数据|检查|结果|评审|试验|结论|核查|调查|反馈|审核|签字){1,7}',
        t,
    ):
        return True
    if n in (3, 5, 6, 7) and re.fullmatch(
        r'(?:现有|当前|目前|本次|现在|首件|首检|测量|数据|表|证据|结果|仅有|只有|仅|核对|本件){1,6}(?:只能证明|只限|仅限于|仅限|仅证明|只有|以原表为准)(?:本件|该件|这件|这一件|首检数据|首检表|首件数据)?',
        t,
    ):
        return True
    if (
        n == 4
        and re.fullmatch(
            r'(?:(?:也许|或许|可能|怀疑|推测|猜测|初步怀疑|疑似)(?:是|与|和|跟|为)?[^，。！？]{1,15}(?:有关|相关|所致|导致|引起|造成)|(?:目前|尚|还|仍|暂|原因|原因分析|问题|结论|暂时){0,4}(?:不清楚|不明确|未定|未下结论|不预设结论|在排查|在收集数据|在分析|在调查)(?:阶段|中)?)',
            t,
        )
        and not re.search('已|确认|确定|证实|查明|就是|肯定', t)
    ):
        return True
    if n in (5, 7) and re.fullmatch(
        r'(?:如有必要|如评审认为必要|若有必要|继续观察|继续监测|保留现有频次|(?:目前|暂时|至今)?(?:未|没有|尚未)(?:改动|调整|修改|更换)(?:任何|设备|工艺)?(?:参数|刀具|夹具|设置)|(?:修订稿|方案|文件|草案|规程|标准|计划)(?:尚|还|仍)?未(?:发布|实施|生效|下发|签批|执行))',
        t,
    ):
        return True
    if n == 1 and re.fullmatch(
        '(?:职责|任务|角色|分工|小组|名单|人员安排|计划|方案)(?:已|已经)?(?:初拟|拟|拟好|拟定|草拟|起草)(?:尚|仍)?待(?:批准|确认|审核|批复|签核|审批)',
        t,
    ):
        return True
    if n in (3, 5, 6, 7, 8):
        if STOP.fullmatch(t) or PENDING.fullmatch(t) or PROPOSAL.fullmatch(t):
            return True
        if re.fullmatch(
            rf'(?:复测|签字|审批|核验|验证|风险|复核|审核|检验|结果|合格|通过|复验|报告|与|和|结论|数据|评审|完成|原因查明|待|等|及){{1,7}}(?:之)?后(?:再)?(?:由|交由|请)(?:质量|质检|工艺|生产|部门|车间|技术)?(?:负责人|工程师|主管|经理|主任|责任人)(?:再|来)?(?:决定|判断|评估|考虑|评审)(?:能否|是否|可否)?{NEXT}',
            t,
        ):
            return True
        if re.fullmatch(
            rf'(?:验证|整改|处置|预防|复核|培训|复测|复验)?(?:计划|方案|安排|报告|记录|意见|结果)?(?:待|等){ACT}(?:完成|通过|结束|出结果)?后(?:再|由主管)?(?:补充|补录|填写|安排|拟定|评审|确认|审核|决定|讨论|再定)',
            t,
        ):
            return True
        if re.fullmatch(
            r'(?:现|目前|本件|本批|该批|已经|经审核|经评审|现已|据此|已|均|可|直接|可直接|同意|允许|批准|可以|决定|建议直接){1,6}(?:放行|批准|同意)(?:本批|整批|全批|该批|整批产品|批量)(?:生产|流转|出货|交付|投产|产品)?',
            t,
        ):
            return '首件记录不能作为批量放行授权'
    if n == 4:
        if re.fullmatch(
            r'(?:[\u4e00-\u9fff]{1,12}的)?(?:原因|根因|问题|归因)(?:目前|还|仍|暂|尚|在|尚在|正在|继续|需|没|未|没有|未能|不能|无法){1,5}(?:确认|确定|排查|核实|调查|分析|查明|定位|明确|证明)(?:中)?',
            t,
        ) or re.fullmatch('(?:尚|还|未|没|暂|没有|不|不能|无法|并未){1,3}(?:作出|作|做出|做|明确)?(?:归因|定论|归责|认定)', t):
            return True
        if re.fullmatch(
            r'(?:经查|经调查|调查发现|现已确认)?(?:m\d+|工件|本件|本次|该件|产品|该点|尺寸|异常|偏差|超差|偏大|偏小|越限|问题|偏移|不良|失效|故障|的原因){1,6}(?:是|系|是由|由于|由|因为)[^，。!?]{2,36}(?:导致|造成|引起|所致|引发|形成)(?:的)?',
            t,
        ) and not re.search('可能|或许|是不是|是否|也许|假设|疑似|据说|怀疑|未确认|不一定|推测|无法|不排除|不是|并非|如果|若|或是|尚待', t):
            return '否定某个操作仍可构成归责，需调查或验证记录'
    if n in (5, 6, 7):
        if re.fullmatch(
            r'(?:独立|本次|再次|重新|最新|现场|二次|经|经由|复测|复验|复查|复检|验证|检测|试验|检查|测试|复核|数据|记录|结论|报告|结果|显示|表明|判定|为|均|全部|都|评价){1,7}(?:优良|优异|良好|符合要求|达标|满足要求|达到标准|无异常|无问题|合格|正常|完全合格)',
            t,
        ) and re.search('复测|复验|复查|复检|验证|试验|测试|复核', t):
            return '复测或验证结论缺少独立数据'
    return None


def assignments(m, t):
    # Separate parallel groups, ordered predicates and inclusive alternatives.
    single = rf'({SET})(?:均|都|为|属|按|是)?({ACTION_STATE})'
    grouped = re.fullmatch(rf'{single}(?:、{single})+', t)
    ordered = re.fullmatch(
        rf'({LIST})(?:分别|依次|按|分别按|依次按)({ACTION_STATE}(?:、{ACTION_STATE})+)(?:标识|处理|标注|分类)?',
        t,
    )
    either = re.fullmatch(
        rf'({LIST})(?:均|都)?(?:按|为|属于)?({ACTION_STATE})(?:或|或者)({ACTION_STATE})(?:处理|标识|分类)?',
        t,
    )
    if grouped:
        ops = [(m.selected(a), [b]) for a, b in re.findall(single, t)]
    elif ordered:
        ids = m.selected(ordered[1])
        preds = ordered[2].split('、')
        if len(ids) != len(preds) or len(ids) != len(set(ids)):
            m.hold('点号与各判定无法唯一配对')
            return True
        ops = [([i], [b]) for i, b in zip(ids, preds)]
    elif either:
        ops = [(m.selected(either[1]), [either[2], either[3]])]
    else:
        return False
    from facts105 import test_state, state_label

    for ids, conditions in ops:
        if not m.bind(ids):
            continue
        for i in ids:
            m.active = [i]
            m.add(
                '逐点状态',
                '或'.join(conditions),
                state_label(*m.values[i]),
                any(test_state(p, m.values[i]) for p in conditions),
                i,
            )
    return True


def clauses(line, m):
    offset = 0
    prior = ""
    for raw in previous(line, m):
        t = normalize(raw)
        pos = line.find(raw, offset)
        if pos >= 0:
            offset = pos + len(raw)
        m.next_gap = bool(
            pos >= 0 and re.match(rf'^[，,]\s*{DELTA}(?=[，,。;；]|$)', line[offset:])
        )
        m.note(raw, getattr(m, "unit", "mm"))
        preceding, prior = prior, t
        if explicit(m, t, preceding):
            continue
        if m.section != 2 and cross_section(m, t):
            continue
        if m.section in (2, 3, 6):

            if assignments(m, t):
                continue
            if m.section != 2 and m.reading(t):
                continue
        if (
            m.section == 4
            and t in ('经查', '经调查', '调查发现')
            and re.match(r'^[，,][^。，,；;]{1,45}(?:造成|引起|所致|导致|引发)', line[offset:])
        ):
            continue
        if m.section != 2:
            verdict = status(m.section, t)
            if (
                m.section == 6
                and re.fullmatch('(?:均|全部|都)?(?:符合要求|满足要求|达标|效果良好)', t)
                and re.search('复测或验证结论', ' '.join(str(f['actual']) for f in m.result))
            ):
                verdict = '验证结论缺少复测明细'
            if verdict is True:
                continue
            if verdict:
                m.note(raw, 'mm')
                m.add('证据范围', raw, verdict, False)
                continue
        yield raw


def analyze(rows, draft):
    return core_analyze(
        rows, draft, engine=Measurements, splitter=clauses, classify=intent, explain=claim
    )


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call, *, analyzer=analyze):
    results = core_audit(group, call, analyzer=analyzer)
    # Older clients display prospective statements separately. This is a
    # display hint only. Never remove a remote objection from block.
    for doc, result in zip(group, results):
        advisory = []
        for n in result['before'] or []:
            line = doc['draft'][n - 1].strip()
            if n == 2 or n in result['local'] or n in result['manual']:
                continue
            if re.fullmatch(
                r'(?:请|建议|拟|计划|待)(?:先|再|进一步)?(?:复核|检查|核对|排查|核查|核实|复验|复测|测量|验证|调整|调查)(?:量具|记录|数据|工件|尺寸|夹具|设备|原因|读数|定位|刀具|首件|报告|原表|参数|工装|偏差|工艺|测点){1,4}。?',
                line,
            ):
                advisory.append(n)
        result['advisory'] = sorted(advisory)
    return results
