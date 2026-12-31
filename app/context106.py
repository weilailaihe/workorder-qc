"""Checks whose scope must be explicit. A proposal is never proof of execution."""

import re
from facts105 import COUNT, ROW, LIST, V, integer, quantity, test_state
from summary106 import KIND, WHO

# Use explicit dimensions for equivalences. An unlabelled integer is never mm.
WIDTH = re.compile(rf'(?:公差带宽度?|公差带|公差)(?:是|为)?({V})')
ALIAS = re.compile(rf'(?:即|相当于|折合|也就是)({V})')
COUNTED = re.compile(
    rf'({WHO})?(?:中|内)?(?:仅有|只有|仅|共有|总共|共|有)({COUNT}){ROW}(?:为|属于)?({KIND})'
)
DIRECTIONS = re.compile(
    rf'({LIST}|{WHO})?(?:的)?(?:厚度|尺寸|孔径|外径|内径)?(?:超差|越限)(?:点)?(?:方向不一|方向相反|一高一低|分布在上下限两侧)'
)
EDGE = re.compile(rf'({LIST})(?:都|均)?(?:正好|刚好|恰好|恰)?(?:到|达|达到)(上限|下限)')
RECORD = re.compile(rf'({LIST})(?:可|可以)?(?:继续|照常|正常|按首检流程|继续按首检流程)记录')
# Require a concrete request, time constraint or explicit lack of a conclusion.
# No free-text suffix may absorb a second assertion.
WAIT = re.compile(
    r'(?:本次|现阶段|现在|本段|暂时|目前|当前|仍|尚|暂|故|还|先|暂时还)?'
    r'(?:(?:不|未|尚未)(?:预设|预判|评价|作出|给出|下|作|做)(?:验证|复测|复验|首件|合格|放行|最终)?(?:结果|结论|判断|判定)'
    r'|(?:无|暂无|尚无|没有)(?:验证|复测|复验|放行|审批)(?:结果|结论|记录)'
    r'|(?:不|未)(?:急于|立即|擅自)?(?:修改|改动|调整|变更)(?:任何)?(?:记录|参数|文件|工艺|方案)?'
    r'|(?:本件|首件|该件|首检|工单|报告)?(?:挂起|未到关闭条件|待签批|待审批|待复核|待确认|待调查|待验证|待判定|待补证))'
)
BOUNDARY = re.compile(
    r'(?:目前|现在|现有|手里|仅有|只有|现|依据|根据|这|仅|一张|一份|本|该|原始){0,5}'
    r'(?:首检|首件|首件测量|实测|检验)(?:表|数据|记录|报告)'
    r'(?:(?:是|为)唯一(?:的)?(?:证据|依据)|(?:未附|不含|没有|缺少)(?:独立)?(?:复测|审批|复检|签认)(?:数据|记录|凭证|结果)'
    r'|(?:只|仅|只能|仅能)(?:说明|证明|反映|看|代表)(?:本件|该件|这一件|此件|这件)(?:情况|状态|尺寸|结果)?)'
)
LATER = re.compile(
    r'(?:(?:复测|验证|复验)(?:结论|结果)?(?:明确|完成|出来|确认)后(?:再)?(?:提交)?(?:评审|复核|审核|判定)'
    r'|(?:复测|复核|验证)(?:结论|结果)?(?:需|须|应)?(?:依据|以)(?:正式|独立|实际)?(?:复测|复验|复检)(?:数据|记录|结果)?(?:为准)?'
    r'|(?:现|拟|计划|准备|待)?提交(?:品质|质量|工艺|技术)?(?:负责人|主管|经理|工程师)?(?:审核|评审|复核|签批|审批)'
    r'|(?:由|交由)(?:工艺组|质量组|组长|主管|负责人)(?:评估|评审|审核|批准后实施)'
    r'|(?:本|该|这份)?(?:报告|表|记录|首检表)(?:不构成|不能作为|不作为)(?:放行|审批|结案)(?:的)?依据)'
)
PLAN = re.compile(
    r'(?:(?:准备|拟|计划|建议|请|需|还需|须|还要|应)(?:先|再|进一步)?(?:核对|核实|检查|排查|查|查阅|测量)'
    r'(?:刀补|刀具|设备|模温|保压|装夹|夹具|模具|工艺|对刀|量具|参数|和|与|实际|尺寸|记录|数据){1,6}(?:来验证|以验证)?'
    r'|(?:准备|拟|计划|建议)?(?:先|暂时)?(?:暂停|暂缓|停止)(?:本件|该件|工件|首件)?(?:流转|转序|放行)'
    r'|(?:不|不得|禁止)(?:进入|转入)下(?:一)?道(?:工序|流程|烧结|加工|装配)'
    r'|(?:在)?(?:复测|评审|审批)(?:和审批)?(?:结论|结果)?(?:出来|确认|明确)?前(?:不转入下工序|不流转|不放行)?'
    r'|(?:也|均|都)?(?:需|应|须)(?:先)?隔离(?:并)?复测)'
)
# Distinguish a hypothesis from an established cause. Only bounded noun phrases.
FACTOR = r'(?:刀具|刀补|设备|模温|压力|保压|定位销|定位|装夹|工装|夹具|模具|材料|工艺|间隙|焊接|回弹|磨损|偏斜|偏移|波动|变形|偏大|偏小|松动|不足|过高|过低|或|和|与|因素|成型|顺序|镶件|参数)'
HYPOTHESIS = re.compile(
    rf'(?:(?:估计|怀疑|推测|猜测|有人猜|可能|初步怀疑|疑似|暂列)(?:与|跟|为|是)?{FACTOR}{{1,6}}(?:有关|相关)?'
    rf'|{FACTOR}{{1,6}}(?:均未排除|是排查方向之一|均需排查|待验证|需排查)'
    rf'|(?:暂时|目前|尚)?不(?:指向{FACTOR}{{1,5}}|臆测具体环节))'
)
CONFIRMED = re.compile(
    rf'(?:(?:本件|{LIST})?(?:偏小|偏大|超差|越限|异常)?(?:的)?(?:根本原因|根因|原因)(?:是|为){FACTOR}{{1,6}}'
    rf'|(?:原因|根因)?(?:现已|已|已经)(?:确定|定位|查清|查明))'
)
CLOSED = re.compile(
    r'(?:本件|本单|该件|该单|报告)?(?:可|可以|已经|已|同意|批准)(?:直接)?(?:关闭|结案|进入下道工序|转入下道工序|转入下道)'
)


def explicit(m, t, preceding):
    n = m.section
    if n == 2:
        alias = ALIAS.fullmatch(t)
        width = WIDTH.fullmatch(preceding) if alias else None
        if width:
            source = quantity(width[1], m.unit)
            alternate = quantity(alias[1], m.unit)
            if source is None or alternate is None:
                m.hold('换算前后的单位必须明确')
            else:
                m.add('单位换算', t, f'前句公差 {source} μm，换算值 {alternate} μm', source == alternate)
            return True
        if re.fullmatch(r'(?:也|均|都)?(?:需|应|须)(?:先)?隔离(?:并)?复测', t):
            return True
        return False
    if n not in (3, 4, 5, 6, 7, 8):
        return False
    if WAIT.fullmatch(t) or BOUNDARY.fullmatch(t) or LATER.fullmatch(t) or PLAN.fullmatch(t):
        return True
    if n == 4:
        if HYPOTHESIS.fullmatch(t):
            return True
        if CONFIRMED.fullmatch(t):
            m.add('证据范围', t, '根因定论需要独立调查或验证记录', False)
            return True
    if n in (6, 8) and CLOSED.fullmatch(t):
        m.add('证据范围', t, '首检数据不足以证明已获放行或关闭授权', False)
        return True
    if n not in (3, 4, 6, 8):
        return False
    hit = COUNTED.fullmatch(t)
    if hit and (hit[1] or (n in (3, 4) and not m.current)):
        state = hit[3]
        matches = [i for i, r in m.values.items() if test_state(state, r)]
        m.active = m.all[:]
        m.add('首检范围计数', t, f'{state} {len(matches)} 处',
              len(matches) == integer(hit[2]), matchingPoints=matches)
        return True
    if n not in (3, 4):
        return False
    direction = DIRECTIONS.fullmatch(t)
    if direction:
        scope = direction[1] or ''
        if not scope and m.current:
            return False
        ids = m.selected(scope) if scope.startswith('m') else m.all[:]
        if not m.bind(ids):
            return True
        low = [i for i in ids if test_state('偏小', m.values[i])]
        high = [i for i in ids if test_state('偏大', m.values[i])]
        m.add('越限方向', t, f'低于下限 {len(low)} 处，高于上限 {len(high)} 处',
              bool(low and high) and (not scope.startswith('m') or len(low)+len(high)==len(ids)),
              lowerPoints=low, upperPoints=high)
        return True
    edge = EDGE.fullmatch(t)
    if edge:
        ids = m.selected(edge[1])
        if m.bind(ids):
            m.check_state(ids, '等于'+edge[2])
        return True
    entry = RECORD.fullmatch(t)
    if n == 3 and entry:
        m.bind(m.selected(entry[1]))
        return True
    return False
