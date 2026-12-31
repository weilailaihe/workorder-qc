"""Verify first-piece summaries in nonmeasurement sections, without implying release."""

import re
from facts105 import COUNT, ROW, integer, test_state
from facts105 import LIST, V

SET = rf'(?:{LIST}|[前后]{COUNT}{ROW})'

OUT = r'(?:越限|超差|超限|越界)'
EDGE = r'(?:触限|触边|压线)'
KIND = rf'(?:{OUT}|{EDGE}|严格限内|限内)'
WHO = r'(?:本件|该件|本轮|本次|首检表|首检|首件|测量表|该首件|本表|原表)'
PREFIX = rf'(?:目前|当前|现有|现在|只能|仅能|可以|确认|只|仅|已|可|据|依据|根据|{WHO}|结果|数据|显示|发现|尺寸|测点){{0,6}}'
PAIR = rf'({KIND})(?:和|与|或|及|、)({KIND})'
NO = re.compile(
    rf'{PREFIX}(?:无|未见|没有|未发现|未检出)(?:任何)?({KIND})(?:和|与|或|及|、)?({KIND})?(?:点|测点|项|情况)?'
)
BOTH = re.compile(rf'{PREFIX}(?:存在|有){PAIR}(?:各(?:有)?({COUNT}){ROW})?')
ONE = re.compile(rf'{PREFIX}(?:存在|有|已发现|发现)(?:了)?({KIND})(?:项|点|测点)?')
UNIFORM = re.compile(
    rf'((?:{WHO}|尺寸|数据|测点){{0,3}})(?:({COUNT}){ROW})?(?:都|全部|均|全)?(?:严格)?(?:在|处于|位于)?(严格限内|限内|触限|越限|未越限)'
)
SIGNED = re.compile(
    rf'(?:其中|共有|共)?({COUNT}){ROW}(?:越限|超差)(?:的)?(?:方向)?(?:相反|一高一低)'
)
LIMIT_ALIAS = re.compile(
    rf'({SET})(?:的)?(?:实测值?|读数)?(?:都|均)?(?:等于|恰等于|正好等于|与)(?:各自|对应)?(?:的)?(?:限值|界限|边界)(?:相同|重合|相等)?'
)
SERIES = re.compile(
    rf'({SET})(?:的)?(?:外径|内径|孔径|厚度|长度|高度|直径)(?:依次|分别)?(?:为|是)({V}(?:[、和与]{V})+)'
)
STRICT_OUTCOME = re.compile(
    r'(?:已|已经|现已|均已|都已)?(?:确认|核实|判定|认定)?(?:属|属于|系|确系|是|归为|判定为)(?:设备|人为|人员|工艺|工装|原料|材料|操作|来料|加工|检验|装配|操作员|供应商|机器|夹具){1,3}(?:责任|原因|问题|失误|故障|不良|过错)'
)
EFFECT = re.compile(
    r'(?:复测|复检|复验|整改|预防|纠正|措施|对策|效果|检验|验证|试验|处理|调整|修改|改进|方案|防错|考核|培训){1,5}(?:结果|效果|已|均|全部|都|完全|确实|经|显示|为|验证|证明|确认){0,5}(?:有效|通过|见效|生效|合格|符合要求|已解决|达标)'
)
SINGLE_SOURCE = re.compile(
    r'(?:当前|现有|现在|手里|目前|仅有|只有|依据|按照|这|这张|一张|一份|本|该|单件|首件|首检|原始|测量|检验|表|报告|记录|证据|结果|数据|本身){1,9}(?:仅|只|仅能|只能|仅可|只可)(?:证明|说明|反映|支持|表明|描述|代表|涉及|覆盖|限于)(?:本件|这一件|此件|该件|首件|本次)(?:的|测量|数据|记录|情况|描述|结果|检验|首检|尺寸|本身|而已){0,4}'
)
DEFER = re.compile(
    r'(?:本件|本报告|该件|本单|目前|现阶段|仍|暂时|先|暂|保持|继续){0,4}(?:挂起|待审批|待审|暂停流转|暂缓结案|待评审|暂不关闭|尚未关闭|未获放行|待复测|等待复测结论|未作判定|未作结论|未作最终判定|不做合格判定|尚未作出最终结论)'
)
DOCUMENTATION = re.compile(
    r'(?:当前|现阶段|本段|目前|本稿|暂时|本次|当前阶段|暂|还|尚|仍|现|原|只有|仅有|首检表外|没有|缺少|无|未见|暂无|未|没有提供|尚未提供|未提供|未填写|未填|未提交|无其他|仅|只|一张|这张){1,6}(?:任何|其他|本件|独立|原始|正式|首件|首检|复测|复核|复验|验证|测量|检测|检验|报告|数据|表|记录|结果|结论){1,6}'
)


def cross_section(m, t):
    n = m.section
    if n not in (3, 4, 5, 6, 7, 8):
        return False
    if (n == 4 and STRICT_OUTCOME.fullmatch(t)) or (
        n in (5, 6, 7)
        and EFFECT.fullmatch(t)
        and len(t) > 4
        and (re.search('验证|已|考核|培训|效果', t) or t.endswith(('见效', '生效')))
    ):
        m.add('证据范围', m.raw, '归责或执行效果需要独立的调查、验证记录', False)
        return True
    if (
        n == 6
        and re.fullmatch(
            r'(?:独立|已|已经|均已|重新|现场|对|进行|再次|完成|共|全部|所有|本次){1,6}(?:m\d+(?:[、与及和]m\d+)*)?(?:个?测点|的读数|点位)?(?:重新测量|复测|复验|复检|重测)(?:已完成|完成|完毕|结束)?',
            t,
        )
        and re.search('已|完成|完毕|结束', t)
    ):
        m.add('证据范围', m.raw, '已实施的复测需要实际测量记录', False)
        return True
    if SINGLE_SOURCE.fullmatch(t) or DEFER.fullmatch(t):
        return True
    if DOCUMENTATION.fullmatch(t) and re.search('无|未|缺少|没有|只有|仅有', t):
        return True
    if n not in (3, 4, 6, 8):
        return False
    # A retest or a lot assertion can never be validated against first-piece rows.
    if n == 6 and not re.search(WHO, t):
        return False
    if n == 8 and not re.search('首检|首件|本件', t):
        return False
    absent = NO.fullmatch(t)
    exists = BOTH.fullmatch(t)
    single = ONE.fullmatch(t)
    opposite = SIGNED.fullmatch(t)
    all_rows = UNIFORM.fullmatch(t)
    if opposite:
        low = [i for i, (a, b, x) in m.values.items() if x < a]
        high = [i for i, (a, b, x) in m.values.items() if x > b]
        m.active = m.all[:]
        m.add(
            '越限方向',
            t,
            f'低于下限 {len(low)} 处，高于上限 {len(high)} 处',
            bool(low and high) and len(low) + len(high) == integer(opposite[1]),
        )
        return True
    if absent or exists or single:
        if not re.search(WHO, t) and m.current and set(m.current) != set(m.all):
            return False
        m.active = m.all[:]
        cond = absent or exists or single
        expected = 0 if absent else integer(exists[3]) if exists and exists[3] else None
        if exists and '或' in t and expected is None:
            matches = [
                i for i, row in m.values.items()
                if any(test_state(pred, row) for pred in exists.group(1, 2))
            ]
            m.add('首检范围计数', t, f'符合任一状态 {len(matches)} 处', bool(matches), matchingPoints=matches)
            return True
        for pred in cond.groups()[:2]:
            if not pred:
                continue
            hits = [i for i, row in m.values.items() if test_state(pred, row)]
            ok = len(hits) == expected if expected is not None else bool(hits)
            m.add('首检范围计数', pred, f'{pred} {len(hits)} 处', ok, matchingPoints=hits)
        return True
    if all_rows:
        scope, size, state = all_rows.groups()
        if not scope and (not size or integer(size) != len(m.all)):
            return False
        if size and integer(size) != len(m.all) and not re.search(WHO, scope):
            return False
        if size:
            m.total(size)
        m.check_state(m.all, state)
        return True
    return False


def alias(m, t):
    s = LIMIT_ALIAS.fullmatch(t)
    if s:
        ids = m.selected(s[1])
        if m.bind(ids):
            m.check_state(ids, '触限')
        return True
    seq = SERIES.fullmatch(t)
    if seq:
        return m.sequence(seq[1] + '分别为' + seq[2], m.unit)
    if not m.current:
        return False
    match = re.fullmatch(r'(?:恰好|正好|刚好)?(?:与|和)(上限|下限)(?:重合|一致|相同)', t)
    if match:
        return m.check_state(m.current, '等于' + match[1])
    if re.fullmatch('(?:均|都|全部)?未触及(?:边界|界限|限值)', t):
        return m.check_state(m.current, '未触限')
    if re.fullmatch('(?:均|都|全部)?严格位于(?:上下限|界限)之间', t):
        return m.check_state(m.current, '严格限内')
    return False
