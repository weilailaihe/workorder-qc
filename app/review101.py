"""Evidence triage with separate measurement facts, requests and completed acts."""

import re
from decimal import Decimal

from facts101 import Measurements, make, norm, REF, UNIT
from review10 import evaluate as scope_check, previous, prospective, SCOPE, BATCH, FUTURE, prompt
from review92 import TOPICS
from work7 import normalize

SPLIT = re.compile(r'[，,。；;!！\n]|但是|然而|不过|但|却|同时|并且|随后|(?=(?:且|并|仍|也)已)')
RETEST = re.compile('复测|复检|复验|重测|重检|再测|再检|二检')
DONE = re.compile(
    r'(?<![未没])已(?:经|将|由|按|把|完成|对|经由)?|完毕|到位|办妥|签讫|生效|获批|经查证实|予以放行|准予|同意(?:放行|关闭|结案|入库|出货)|(?:复测|复检|复验)(?:结果|显示|后)?(?:为|合格|达标|正常|通过|恢复|完成)|(?:隔离|整改|封存|签字|确认|处置|培训|批准|修复|放行)完成'
)
NEG = re.compile(
    r'不得|不能|并未|无权|禁止|不予|不准|尚未|尚无|未获|没有|未做|未见|未能|没查|不适用|尚不|暂不|暂缓|不按|未放|不放|不允许|不代表|无证据|不可|未完成|待确认|尚缺|不作|未确认|未进行|未批准|未执行|不宜|未查明|未验证'
)
PLANS = re.compile(
    r'拟|计划|安排|建议|若(?!干)|如果|如需|可能|疑似|疑为|或为|或与|是否|请|待|打算|假设|考虑|预计|暂定|预防|需核|应当|须|方可|后再|才可|才能|等(?:待|着|批准|复测|审批|签|批量)|后决定|再定|再说|再判|需复测|需隔离|要复测|需补|需确认|需验证|应隔离|^需|^应|^将|^先|^查验|^核实|^核对'
)
ACTION = re.compile(
    r'修改|改回|换刀|调机|更换|锁紧|调节|调整|重做|返工|隔离|整改|封存|培训|处置|纠正|遏制|重新|校准|复测|更正|修整|修复|解决|预防|更改'
)
PRACTICE = re.compile(
    r'加强|完善|加严|定期|每班|每模|每周|每次|台账|维持|保持|首件点检|首件检查|检查频次|检验频次|首检频次|抽检频次|以后|持续|强化|跟踪|做好|建立|更新|增加|列入|纳入'
)
HYPOTHESIS = re.compile(
    r'可能|假设|尚未|怀疑|待查|待验证|待核|不代表|不能|若|应查|或许|或为|疑似|建议|尚无|未见|需确认|待确认|是否|无证据|尚无|未核|请|尚不|未确认|不排除'
)
ASSIGNED = re.compile(
    r'负责|牵头|分工|跟进|质检|班长|组长|工程师|检验员|复核员|主管|工艺|操作员|记录员'
)
DIMENSION = re.compile(
    r'实测|首测|初测|测得|读数|尺寸|测点|首检|首件|上下限|[上下]限|公差|触限|越限|超差|限内|限外|超[上下]差|mm|微米|毫米|厘米|[μu]m|\d+\.\d+'
)
NONFACT = re.compile(
    r'(?:无须|无需|不需要|不用|不必|不需)(?:再|深入)?(?:隔离|处置|归因|追责|纠正|遏制|整改|复测|重测|原因分析)'
)
DENY = re.compile(
    r'(?:(?:复测|复验|复检)(?:前|完成前|之前))?(?:暂|仍|均|先|现|还|暂时)?不(?:按(?:严格)?限内|予|得|准|可|能|允许|直接|再|予以)?(?:放行|出库|转序|关单|关闭|流转|发货|入库)'
)
FUTURE_CLOSE = re.compile(
    r'(?:等(?:待)?|待|经)?(?:各项|全部|核验|验证|审批|批准|签字|主管|审核|复测|评审|复核|措施|完成|待|通过|确认|后|再|才|方可|统一|后续|即可)+(?:审批|审核|批准)?(?:关闭|关单|结案|放行)(?:工单|本单)?'
)
PLAN_END = re.compile(
    r'(?:均|都|仍|还)?(?:须|需|应|得|待)(?:先|再)?(?:隔离并?|重新|安排|进行)?(?:复测|复验|复检|重测|补测|复核)(?:确认)?$'
)


def intent(n, t, clear):
    """Recognise a whole prospective/negative clause. Never hide an adjacent action."""
    if not t or t.endswith('?'):
        return 'question'
    if re.search(r'并非没有|并非未|并非不|不能说没|不是没', t):
        return 'assertion'
    if re.fullmatch(
        r'(?:复测|复检|复验)(?:合格|达标|通过)前(?:不准|不得|禁止|暂不|不)(?:放行|归档|转序|出库)', t
    ):
        return 'plan'
    if re.match('^(?:若|如果|假设|待|建议|计划)', t) and not re.search('已|完毕|生效|确定为|获准', t):
        return 'plan'
    if re.fullmatch(
        r'(?:若|如|如果|待)?(?:复测|复验|复检|重测)(?:全部)?(?:合格|通过|达标)(?:后(?:方可|才可|才|再|可)?(?:申请|提交|批准)?(?:放行|关闭|归档|审批|结案))?',
        t,
    ) and re.search('^若|^如|^待|后', t):
        return 'plan'
    if re.fullmatch(r'(?:再|然后|后续)?提交(?:质量|主管)?(?:审批|审核|签字)', t):
        return 'plan'
    if FUTURE_CLOSE.fullmatch(t) or DENY.fullmatch(t):
        return 'plan'
    if re.fullmatch(r'(?:暂|现|本件|目前|该件|该点|这两点)*' + NONFACT.pattern + '(?:措施|操作)?', t):
        return 'plan' if clear or not re.search('隔离|复测|重测|遏制', t) else 'unsafe'
    if re.search(
        '尚未|未曾|从未|未做|尚无|并未|未完成|未验证|未确认|未执行|未批准|未获|未签|未进行|未能|禁止|不得|不能|未放行',
        t,
    ) and not re.search('已|获准|仍然|照常|但|却', t):
        if not re.search('已|仍可|照样|直接放行|复测合格|已经', t):
            return 'negative'
    if DONE.search(t) or re.search('确认.*所致|确定为|责任在|根因是|根因为|系.+所致', t):
        return 'assertion'
    if (
        re.search(r'负(?:全责|主责|责[任])|担责|归责', t)
        and not HYPOTHESIS.search(t)
        and not NEG.search(t)
    ):
        return 'assertion'
    if n == 4 and re.search(r'^疑|疑与|未定|还没|尚待|不适用|观察|后续关注', t):
        return 'plan'
    if re.search(
        '未经核实|未关闭|未定论|未定|未见|无复测记录|必要时|无需分析|不用改|先别|别流转|等复测|未发现异常|后续|再调整|再修正|点检|维持',
        t,
    ):
        return 'plan'
    if n == 1 and ASSIGNED.search(t) and not re.search('责任|归责|失职|失误', t):
        return 'assignment'
    if PLANS.search(t) or NEG.search(t) or FUTURE.search(t):
        return 'plan'
    if n in (3, 5, 7) and (
        PRACTICE.search(t)
        or re.search(
            r'(?:隔离|复测|暂缓|先别|暂扣|先行|留样|重检|排查|检验|暂存|保留|预防|再印一遍|补测|复查|更换)(?:并复测|复测|措施|开|一下|确认)?$',
            t,
        )
    ):
        return 'plan'
    if n == 4 and re.search(
        '无异常|没异常|未见异常|原因不明|原因未知|先不猜|原因未定|不归因|暂无|可能|待查|未查|暂未|无超差',
        t,
    ):
        return 'negative'
    return 'unclassified'


def extra_claim(n, t):
    if HYPOTHESIS.search(t) and not DONE.search(t):
        return
    if re.search(
        r'(?:是|系|为|乃|确属).{0,12}(?:根因|主因|唯一原因|直接原因|原因)$|归因(?:是|为)|(?:根因|原因)(?:已)?(?:确定|查明|锁定|坐实)(?:为|是|在于)',
        t,
    ):
        return '认定根因需提供验证记录'
    if re.search(
        r'(客户|顾客|用户)(?:已|曾|来电)?(?:反映|反馈|投诉|索赔|退货|反应|表示|认可|接受|签收)', t
    ) and not NEG.search(t):
        return '客户陈述需提供原始反馈或签收记录'
    if n in (3, 5, 7) and (
        (DONE.search(t) and ACTION.search(t))
        or re.search('问题(?:已经|已)?解决|偏差消除|返工结束|处置完毕', t)
    ):
        return '措施完成或问题解决需执行和验证凭证'
    if re.search(
        r'(?:准予|同意|批准|可以|允许|可直接|即可|均可)(?:直接)?(?:流转|转下序|转入下道|转序|放行|出货|交付|入库|关闭)',
        t,
    ) and not NEG.search(t):
        return '转序或关闭需审批凭证'


def analyze(rows, draft, *, engine=Measurements, splitter=None, classify=intent, explain=extra_claim):
    if (
        type(draft) != list
        or len(draft) != 8
        or any(type(t) != str or not t.strip() or len(t) > 350 for t in draft)
    ):
        raise ValueError('需提供八段非空草稿，每段至多350字符')
    if not isinstance(rows, list) or any(type(r) != list or len(r) != 3 for r in rows):
        raise ValueError('需要首检表的下限、上限和实测值')
    # Production input is normalized to mm before the review step.
    rows = normalize([r + ['mm'] for r in rows])
    clear = all(Decimal(a) < Decimal(x) < Decimal(b) for a, b, x in rows)
    facts = []
    shadow = []
    for n, line in enumerate(draft, 1):
        m = engine(rows, n)
        filtered = []
        unexplained = []
        if re.fullmatch(r'需核查行[\d,]*,逐行判定见原始记录。?', norm(line)):
            facts.extend(scope_check(rows, line, n))
            shadow.append('待核实。')
            continue
        unit = 'mm'
        unknown_unit = False
        for raw in (splitter(line,m) if splitter else SPLIT.split(line)):
            t = norm(raw)
            if not t:
                continue
            declaration = re.search(
                r'(?:单位|单位为|单位是|以)(?:为|是|:)?(' + UNIT + r')(?:计|为单位)?', t
            )
            if declaration:
                unit = declaration[1]
                t = t.replace(declaration[0], '').strip('()')
                raw = t
                if not t:
                    continue
            elif '单位' in t and re.search('单位为|单位:|单位是', t):
                unknown_unit = True
                m.raw = raw
                m.hold('原文标注的长度单位不受支持')
                continue
            pending = PLAN_END.search(t)
            # Remove only a trailing request, never a completed action before it.
            evidence = PLAN_END.sub('', t) if pending else t
            part = classify(n, evidence, clear)
            safe = part in ('question', 'negative', 'plan', 'assignment')
            if part == 'unsafe':
                facts.append(make(n, raw, '处置要求', raw, '存在触限或越限点，不能省略隔离复测', False))
                continue
            if (
                n == 4
                and re.fullmatch('首检超差|首件超差', evidence)
                or n == 3
                and evidence == '首件合格'
            ):
                rows_ok = (
                    clear
                    if '合格' in evidence
                    else any(not Decimal(a) <= Decimal(x) <= Decimal(b) for a, b, x in rows)
                )
                facts.append(
                    make(
                        n,
                        raw,
                        '首件状态',
                        raw,
                        '与原表一致' if rows_ok else '与原表的触限或超差状态不符',
                        rows_ok,
                    )
                )
                continue
            if not safe:
                why = explain(n, evidence)
                if why:
                    facts.append(make(n, raw, '证据范围', raw, why, False))
                filtered.append(evidence)
            if SCOPE.search(evidence) or BATCH.search(evidence):
                facts.extend(
                    f
                    for f in scope_check(rows, evidence, n)
                    if '批次' in f['field'] or '客诉' in f['field']
                )
                m.reset()
                continue
            if (
                not clear
                and not safe
                and re.search('可(?:正常)?流转|可按限内放行|可转下序|直接转序', evidence)
            ):
                facts.append(make(n, raw, '转序条件', raw, '存在触限或越限测点，应隔离复测', False))
                if not DIMENSION.search(evidence):
                    continue
            if (
                pending
                and (
                    n != 2
                    or re.fullmatch(r'(?:[一二两三四五六七八九十]+|\d+)(?:处|点)(?:均)?', evidence)
                )
                and not DONE.search(evidence)
            ):
                continue
            if safe and RETEST.search(evidence) and not REF.search(evidence):
                continue
            if (
                not evidence
                or safe
                and not (
                    DIMENSION.search(evidence)
                    and not re.search(
                        '是否|假设|如果|^若|^建议|^拟|^请|^待|核实后|^计划|疑似|待验证', evidence
                    )
                )
            ):
                if n != 2 or not (PLANS.search(t) or PLAN_END.search(t)):
                    m.reset()
                continue
            if (
                RETEST.search(evidence)
                or re.search('放行|批准|归因|责任|顾客|客户|转序|可流转|可转下序', evidence)
                and not DIMENSION.search(evidence)
            ):
                if not pending:
                    m.reset()
                if not safe:
                    unexplained.append(raw)
                continue
            if n == 2 or (
                n != 1
                and not safe
                and (
                    REF.search(evidence)
                    and DIMENSION.search(evidence)
                    or re.search('首件尺寸均|所有测点|各点均', evidence)
                )
            ):
                if not unknown_unit:
                    m.clause(raw, unit)
            elif not safe:
                unexplained.append(raw)
        facts.extend(m.result)
        shadow.append('，'.join(filtered) or '待核实。')
        for raw in unexplained:
            t = norm(raw)
            if n == 1 and not any(re.search(rx, t) for _, rx in TOPICS):
                continue
            if re.search(
                '(^|均)无异常|未见异常|维持|建议|待|禁止|不按|不得|尚未|不再|未查|无需|不放|已量完', t
            ):
                continue
            if n == 4 and HYPOTHESIS.search(t):
                continue
            if n == 2 or n > 2 or DONE.search(t):
                facts.append(make(n, raw, '执行状态', raw, '需明确这句话是建议还是已发生的事实', None))
    legacy = previous(rows, prospective(shadow))
    for n, reasons in legacy.items():
        for why in dict.fromkeys(reasons):
            facts.append(make(n, draft[n - 1], '证据范围', draft[n - 1], why, False))
    # A rejected assertion already requires its evidence. Do not count the same
    # assertion twice as unknown. Independent unknown measurements stay pending.
    rejected = {(f['section'], f['quote']) for f in facts if f['verdict'] == '矛盾或缺证'}
    facts = [
        f
        for f in facts
        if not (
            f['field'] == '执行状态'
            and ((f['section'], f['quote']) in rejected or f['section'] in legacy)
        )
    ]
    flags = {}
    for f in facts:
        if f['verdict'] != '矛盾或缺证':
            continue
        why = (
            f['actual']
            if f['field'] == '证据范围'
            else f"{f['source']} · {f['field']} “{f['claim']}” · {f['actual']}"
        )
        a = flags.setdefault(f['section'], [])
        if why not in a and len(a) < 20:
            a.append(why)
    manual = sorted({f['section'] for f in facts if f['verdict'] == '人工核查'})
    return dict(
        reasons=flags,
        local=sorted(flags),
        manual=manual,
        facts=facts,
        needsHuman=True,
        disposition='退回核证' if flags else '待人工解释' if manual else '未发现已知冲突，待主管复核',
    )


def review(rows, draft):
    return analyze(rows, draft)['reasons']


def audit_group(group, call, *, analyzer=analyze):
    """The model sees the original text. Local checks never clear an objection."""
    if not 1 <= len(group) <= 4 or len({d['id'] for d in group}) != len(group):
        raise ValueError('批次编号或大小不正确')
    results = [analyzer(d['docs'][1]['rows'], d['draft']) for d in group]

    def request(batch):
        try:
            response = call(batch)
        except ValueError:
            return {}
        if type(response) != dict:
            return {}
        valid = {}
        for d in batch:
            resp = response.get(d['id'])
            v = resp.get('block') if type(resp) == dict else None
            if (
                type(v) == list
                and all(type(k) == int and 1 <= k <= 8 for k in v)
                and len(set(v)) == len(v)
            ):
                valid[d['id']] = v
        return valid

    answers = request(group)
    retry = [d for d in group if d['id'] not in answers]
    if retry:
        answers.update(request(retry[::-1]))
    for d, result in zip(group, results):
        remote = answers.get(d['id'])
        block = None if remote is None else sorted(set(result['local']) | set(remote))
        result.update(
            id=d['id'], block=block, before=remote, retried=d in retry, complete=remote is not None
        )
        if remote is None:
            result['disposition'] = '远程核查未完成'
        elif block:
            result['disposition'] = '存在异议，待核证'
    return results
