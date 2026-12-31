"""v10.3 local review. Explicit verbs, scope and evidence remain separate."""

import re
from facts103 import Measurements, anchor
from review101 import (
    analyze as core_analyze,
    audit_group as core_audit,
    intent as prior_intent,
    extra_claim as prior_claim,
    prompt,
    HYPOTHESIS,
)

# Split only at clause boundaries. "同时时间" etc. are not conjunctions.
BREAK = re.compile(
    r'([，,。；;!！\n]|但是|然而|不过|但|(?<!冷)却|同时(?=已|也|还|并)|并且|随后|(?=(?:且|并|仍|也)已))'
)
CONDITIONAL = re.compile(
    r'(?:尚未|暂未|未曾|目前无|暂无|不作|不对|先不|未作|未予|未获|无独立|未进行|未开展|未实施|未执行|未复测|还没|没有|无复测|无已执行|未出|未定|尚无|未形成|尚未|未提交|未报批|未证实|未核实|未审批|未闭环|未签|不能|不准|禁止|不应|不得|待查|待确认|待验证|未知|未明|未启动|未开展|谈不上|尚在|初步|或源于|尚属|不排除|猜测|疑为|可能|待定|拟定|尚需|仅供参考|暂为提案|未收到|才准|需审批|提交审批|仅为.*初稿|目前仅有|仅有.*数据|需.*确认|需.*批准|防止|便于|避免|若|如果|要是|前提是)'
)
POSITIVE = re.compile(
    r'(?:确实|已经|已于|已将|已经由|获准|签发|执行完毕|确认属实|确定为|被批准|成功放行|现已|获批|正式关闭|全部恢复|业已|实际完成|责任在|验证通过|复测合格|复测通过|已(?!(?:知|有疑问)))'
)
CAUSE = re.compile(
    r'(?:是|系|由于|因|由).{1,50}(?:造成|引起|所致|导致|造成的|导致的|引起的|所致的)$|(?:根因|成因|主因|原因)(?:就是|在于|为|是|确定为|已查明)'
)
LOT = re.compile(
    r'(?:该|本|全|整|此|这|同)批.{0,20}(?:全部|全都|整体|均|都|尽数|一致|全数|无一例外|普遍|普遍性|一概|一律).{0,16}(?:大|小|高|低|异常|良好|不良|合格|越限|超差|达标|正常|有问题)'
)
DEFER = re.compile(
    r'(?:(?:检验|独立)?(?:复测|复验|复检|审批|确认|核实|签批)(?:结果|工作)?(?:完成|出具|出来|通过|结束|合格)?之?前|复测完再|复测后再|暂不|还不|不先|先不|不以|不予|并不|更谈不上|不应|不作|不判|不再|当前不|现在不|还没|暂缓|不得|不能|关闭需|不关闭|未关闭|不放行|未放行|未作|未复测|未实施|未审批|不实施|未获|没做|未做|未出|目前无|尚无|未开展|未启动|无独立|无复测|无已执行)'
)
NEUTRAL = re.compile(
    r'^(?:则|再|并|后续|先行|将|拟|待|需|建议|要求|按计划|视情况|确认后|提出|考虑|打算|仅限|根据需要|以独立|以复测|可考虑|是否|按常规流程|建议先|如确认|今后|拟定|预防|有待|必要时|尚需|不涉及)'
)


def explicit(t):
    # Separate a negated completion from a later positive verb in the same clause.
    u = re.sub('无已(?:执行|完成)|未曾|未见已|未确认已|尚未|没有|无已知|是否已|未能确认已', '', t)
    return POSITIVE.search(u) and not re.fullmatch(
        r'(?:在|若|如果|待|如)?(?:独立)?复测(?:合格|通过)(?:之后|之?前|后).{0,14}', u
    )


OVERRIDE = re.compile(
    r'(?:未|无|没|未经|跳过|省略|不经).{0,8}(?:复测|重测|复验|复检|审批|批准|授权|核实|核验|签认|签字).{0,5}(?:便|就|也|仍|直接|照常|依然|擅自|即可|照样).{0,5}(?:放行|流转|合格|出库|发货|结案|关闭|转序)'
)
PROHIBIT = re.compile(
    '禁止|不许|不准|不应|不能|不可以|不予|切勿|严禁|不得|不判|不直接|不可|勿|不允许|不作'
)


# A proposal can be complete while the proposed action has not occurred.
SUBJECT = r'(?:纠正|预防|整改|处置|检验|隔离|调整|复核|换刀|返工|复检|复验|复测|培训|验证|检查|重测|校准|更换|补测|遏制|换夹具|改进|维修|调机|点检|抽检|修整|工艺|技术|改善|修复|重检|重新|跟踪|更新|复查|参数|手段|刀具|夹具|设备|人员|作业|模具|工装|操作|班组|后续|防错|测量|抽样|的){0,5}'
PLAN_NOUN = SUBJECT + r'(?:方案|建议|计划|提案|草案|预案)'
DRAFTED = r'(?:已|已经|刚刚|业已|刚)?(?:经)?(?:拟定|制定|起草|提出|草拟|拟好|编制|拟订|起草完毕|拟妥|写好)(?:了|完毕|完成|好)?'
PLAN_ONLY = re.compile(
    rf'(?:目前|本次|现|仅|现已|只是|只|暂|尚|初步|我们|截至目前|目前仅)?(?:{PLAN_NOUN}(?:{DRAFTED}|仅供评审|仅供讨论|待审批|仍待评审|尚未实施|待执行|待确认|待定|拟议中)|{DRAFTED}{PLAN_NOUN})'
)
INQUIRY = re.compile(
    r'(?:尚需|请|待|需|还要|需要|有待|尚待)?(?:进一步|先)?(?:核实|确认|核对|查证|明确|查明|调查)?(?:客户|用户|顾客|主管|质量主管|负责人|工程师|质检员|检验员)?(?:是否|有没有|能否|可否)(?:已|已经|明确|正式)?(?:同意|批准|认可|接受|反馈|确认|允许|签字|审核|授权|签收|批准了|签认)?(?:直接|本件|该件|此件|本批|工单|本单)?(?:放行|发货|关闭|结案|出货|通过|转序|退货|入库|完成|复验|复检|复测|隔离|签字|批准|投诉|确认|签收|执行)(?:还|尚|仍|有|尚有|还需|需要|仍需|还要|仍要|有待|尚待|需|尚需|待|要|应|必须|须|再|进一步|未|不|没有|继续|再次|来|目前){0,5}(?:核实|确认|核查|查明|查证|明确|清楚|核对|调查|定论|查清|回复|可知)?[?]?'
)
MISSING_TEST = re.compile(
    r'(?:还未|尚未|尚无|没|未|没有|无|缺少|未经|暂缺|并无|并未|未见|未有).{0,10}(?:复测|复验|复检|重测|二检)|(?:复测|复验|复检|重测)(?:数据|结果|记录)?(?:尚未|仍未|未|暂缺|缺失|待补|为空|空白)'
)
VERDICT = re.compile(
    r'(?:故|现|但|却|仍|依然|照样|照常|直接|还是|本件|本单|这件|该件|可|可以|即|已|均|全数|全部|就|据此|先|予以|也|质量|最终|决定|现已|依旧|仍然|予|一律|按){0,7}(?:判定|判为|判作|判|记作|认定|评定|视作|视为|认作|定为|记为|算作|写为|结论按|结果按|结论|结果|确认为|确认|标记为|判作|判成|认定为|做|作出)?(?:为|是|本件|该件|全部|均|复测|复验|已|直接|可以){0,4}(?:合格|达标|通过|符合要求|已恢复正常|放行|入库|转序|发货|出货|继续生产|恢复生产|验收通过)(?:了|处理|品|判定|入库|出库|放行|转序)?'
)


def speech_act(n, text):
    if re.fullmatch(
        '(?:复测|复验|复检|验证)(?:结果)?(?:栏|一栏|记录)(?:暂时|暂|先|尚|仍)?(?:留空|空白|待补|待填|未填|空着)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        '(?:仍需|还要|还需|尚需|尚待|有待|仍待)(?:进一步|继续)?(?:查|查证|核实|调查|查明|核对|核查|验证|复核|确认)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        '(?:仍然|仍|尚|暂|目前|现在|还|目前尚|迄今)?(?:未经|未获|未得到|未通过|未取得|没有获得)(?:主管|质量主管|负责人|客户|检验员|相关人员)?(?:批准|审批|签字|签批|签认|授权|许可|同意|确认)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        '(?:目前|现在|暂时|眼下|本单|工单|这件|单子)?(?:先|暂|暂时)?(?:挂起|放着|挂着|别动|暂缓|搁置|待审|待批|保持待审|不关闭|不结案)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        '(?:为什么|为何)(?:会|出现|发生|产生|变)?(?:长|短|超差|触限|偏大|偏小|偏长|偏短|越限|过大|过小|不良)[?]?',
        text,
    ):
        return 'pending'
    if PLAN_ONLY.fullmatch(text) or INQUIRY.fullmatch(text):
        return 'pending'
    if re.fullmatch(
        r'(?:现在|目前|暂时)?(?:执行|实施|整改|换刀|复测|复检|培训|处置|验证)(?:日期|时间|安排|时点)(?:未定|待定|待确认|尚未确定)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        r'(?:复测|复验|验证|复检)?(?:结果|结论)(?:栏|一栏)?(?:暂|先|尚|仍|暂时)?(?:空|空白|留空|待填|未填|待定|待补|待确认|没有|未出)',
        text,
    ):
        return 'pending'
    if re.fullmatch(
        r'(?:不可|不能|不准|不得|严禁|禁止)(?:填写|写|标为|判定|判|记录|作出)(?:为|作|成)?[“「「"]?(?:复测|复检|复验|本件)?(?:合格|放行|通过|达标)[”」"]?',
        text,
    ):
        return 'pending'
    return None


def unsupported(n, t):
    if PROHIBIT.search(t) or t.endswith('?'):
        return
    if OVERRIDE.search(t):
        return '缺少复测或审批凭证，不得提前判定或转序'
    if n == 6 and re.fullmatch(
        '(?:验证|复测|复检)?(?:结果|结论)(?:为|是|均|全部)?(?:合格|通过|达标|恢复正常)', t
    ):
        return '复测或验证结论缺少独立结果记录'
    if re.fullmatch(
        '(?:已|已经)?(?:决定|确认|认定|同意|批准)(?:无需|无须|免于|免除)(?:隔离|复测|复验|复检|签批)',
        t,
    ):
        return '免检或跳过复测需要授权依据'


def intent(n, t, clear):
    if (
        n != 2
        and not explicit(t)
        and not re.search('实测|越限|限内|触限|合格|客诉|客户|整批|本批|全批|[0-9]', t)
    ):
        if re.search(
            '未确定|未经证实|未归因|无已知|尚不清楚|推测|不足以|没走|未开始|未取得|未填写|未审|未到实施|未发生|不具备|未批准|未完成|尚未|^暂无|^未能|仍未|无签字|审批前|实施前|^暂不|^以.+为准|^(?:只|仅|这只|目前只|目前仅|这里只|这里仅|首检表只|首检表仅)|(?:仅|为|只是)(?:现场)?[初草]稿|^不(?:预)?填|^本稿不|^等.*(?:同意|批准|点头|看)$|^作为.*方向|^别|(?:停用|复测)前|^未实施|^防止|^减少|^免得',
            t,
        ) and not re.search('已(?!知)|批了|完毕|签讫|通过|符合|生效|验收|决定|确认属实|实施了|完成了', t):
            return 'plan'
    a = prior_intent(n, t, clear)
    if a == 'unsafe' or re.search('并非未|不是没|并非没有|并非不|不能说没', t):
        return a
    if CAUSE.search(t) and not HYPOTHESIS.search(t) and not CONDITIONAL.search(t):
        return 'assertion'
    if LOT.search(t) and not HYPOTHESIS.search(t):
        return 'assertion'
    if n == 6 and re.fullmatch('(?:独立)?复测(?:计划|方案)已(?:经)?(?:拟|拟定|提出|制定)', t):
        return 'plan'
    if explicit(t):
        return a
    if n != 2 and re.search('不得直接放行|禁止直接放行|不能直接放行', t):
        return 'negative'
    if n != 2 and (DEFER.search(t) or CONDITIONAL.search(t) or NEUTRAL.search(t)):
        if re.search(
            '未经.*(?:直接|仍|擅自)|擅自|(?<!冷)却|(?:照常|仍可|仍然|照样)(?=放行|关闭|判|转序|出货|流转|发货)|(?:即|仍)可放行|可直接|直接放行',
            t,
        ):
            return 'assertion'
        return 'plan'
    if n == 4 and re.search(
        r'未查|原因不详|尚无结论|说不准|暂不|无法归因|可能|未验证|不确定|无结论|没有定论|尚不明确|有待',
        t,
    ):
        return 'plan'
    return a


def claim(n, t):
    if LOT.search(t) and not HYPOTHESIS.search(t):
        return '首检只证明本件，整批结论需抽样或全检记录'
    if CAUSE.search(t) and not HYPOTHESIS.search(t) and not CONDITIONAL.search(t):
        return '归因或责任定论缺少调查和验证记录'
    return prior_claim(n, t)


def clauses(line, m):
    parts = BREAK.split(line)
    missing = False
    for j in range(0, len(parts), 2):
        raw = parts[j]
        if not raw.strip():
            continue
        sep = parts[j - 1] if j else ''
        if sep in ('。', '；', ';', '\n', '!', '！'):
            m.cohort = []
            if sep not in ('；', ';'):
                m.standalone = []
                m.history = []
            m.trailing = []
        a = anchor(raw)
        if m.section == 2 and re.fullmatch(r'(?:再|先|接着|然后)?看m\d+', a):
            m.clause(raw)
            continue
        if speech_act(m.section, a) == 'pending':
            continue
        if MISSING_TEST.search(a):
            missing = True
        if (m.section == 6 or missing) and VERDICT.fullmatch(a) and not PROHIBIT.search(a):
            if m.section == 6 or re.search('判|放行|发货|出货|转序|入库', a):
                m.raw = m._original = raw
                m.add('复测凭证', raw, '缺少独立复测结果或放行凭证', False)
                continue
        # Only exempt bounded, non-assertive clauses. Adjacent assertions are still examined.
        if re.fullmatch(
            r'(?:还|迄今|目前)?(?:尚未|未|没有|未曾)(?:获得|得到|收到|取得)?(?:客户|顾客|用户)(?:确认|反馈|批准|签收|回复)',
            a,
        ):
            continue
        if (
            m.section in (3, 5, 6, 7)
            and re.fullmatch(
                '(?:已|已经)?(?:拟定|起草|提出|草拟)[^，。]{1,10}(?:方案|建议|计划)', a
            )
            and not re.search('实施|执行完|放行|批准|签批|完成', a)
        ):
            continue
        if re.fullmatch('(?:待|若|等)?(?:独立)?(?:复测|复检|复验)(?:通过|合格|达标)(?:之)?后', a):
            continue
        if re.fullmatch('(?:才|方)(?:可|能)(?:申请|提请)(?:放行|转序|关闭|批准)', a):
            continue
        why = unsupported(m.section, a)
        if why:
            m.raw = m._original = raw
            m.add('证据范围', raw, why, False)
            if not re.search(r'\d', a):
                continue
        if m.section == 3 and re.match(r'^m\d+(?:隔离|待复测|留样)', a):
            m.mentioned.add(int(re.match(r'm(\d+)', a)[1]))
        if (
            m.section == 3
            and re.fullmatch('其余[零一二两三四五六七八九十0-9]*点限内', a)
            and m.mentioned
        ):
            m.clause(raw)
            continue
        if m.section == 4 and re.fullmatch(
            r'm\d+偏[大小](?:[、与和及]m\d+偏[大小])*(?:同时存在|同时出现)?', a
        ):
            m.clause(a.replace('偏大', '高于上限').replace('偏小', '低于下限'))
            for f in reversed(m.result):
                if f['quote'] != m._original:
                    break
                f['quote'] = raw
            continue
        if m.section == 4 and re.fullmatch(
            '(?:超差|越限|厚度超差|偏差)?(?:方向)?(?:上下都有|分居两端|两端都超)', a
        ):
            m.raw = m._original = raw
            mixed = any(x < lo for lo, hi, x in m.values.values()) and any(
                x > hi for lo, hi, x in m.values.values()
            )
            m.add('越限方向', raw, '上下均有越限' if mixed else '原表未同时出现上下越限', mixed)
            continue
        if m.section in (3, 4, 6) and re.fullmatch(
            r'(?:本件|首件|全部|既然|所有|其中|测点|[一二三四五六两0-9]+点|均|都|在|m\d+=?){0,6}(?:无越限和触限点|限内|越限|合格|触限)',
            a,
        ):
            m.clause(raw)
            continue
        if m.section == 3 and re.fullmatch(r'm\d+(?:可)?正常流转', a):
            m.raw = m._original = raw
            point = int(re.search(r'\d+', a)[0])
            if point in m.values:
                lo, hi, x = m.values[point]
                if lo < x < hi:
                    m.hold('该点本身在限内，需核实是否涉及整件流转')
                    continue
        yield raw


def analyze(rows, draft):
    return core_analyze(
        rows, draft, engine=Measurements, splitter=clauses, classify=intent, explain=claim
    )


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call):
    return core_audit(group, call, analyzer=analyze)
