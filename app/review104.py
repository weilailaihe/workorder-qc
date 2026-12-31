"""Scope-aware checks for measurements and 8D evidence. No report IDs or model calls."""

import re
from facts103 import Measurements as Base, anchor, V, COUNT, UNIT, idx, quantity, fmt
from review103 import clauses as previous_clauses, core_analyze, core_audit, prompt, intent, claim

PAIR = r'(?:m\d+(?:[、与和及]m\d+)+|(?:前|后)' + COUNT + r'个?(?:测点|点|行|处))'
ENDPOINTS = re.compile(
    rf'({PAIR})(?:的读数)?分别(?:触及?|等于|与|贴着|恰为|达到)([上下]限(?:[、与和及][上下]限)+)(?:持平|相等|一致)?'
)
DIRECT = re.compile(r'(?:m(\d+))?(?:比|较)m(\d+)(?:更|还|要)?(接近|靠近|远离)(上限|下限)')
VALUES = re.compile(
    rf'(?:共)?({COUNT})个?(?:测点|点|行|处)(?:实测值?|读数)?(?:依次|分别)?(?:是|为|:)?({V}(?:[、和与]{V})+)'
)
NONE_INSIDE = re.compile(
    rf'(?:全表|本件|所有|这)?(?:({COUNT})个?(?:测点|点|处|行)(?:中)?)?(?:没有|无|没)(?:任何)?一(?:个)?(?:测点|点|处|行)(?:是|在|属于|为|位于|处于|严格)*(?:限内|上下限之间)'
)
NOUN = r'(?:测点|行|处|点|个点)'


class Measurements(Base):
    def source(self, ids, raw):
        self.raw = self._original = raw
        self.group(ids, '', True)
        return all(i in self.values for i in ids)

    def selected(self, subject):
        if subject.startswith('m'):
            return [int(a) for a in re.findall(r'm(\d+)', subject)]
        k = int(idx(re.match(r'^[前后](' + COUNT + ')', subject)[1]))
        if not 1 <= k <= len(self.all):
            return []
        return list(self.all[:k] if subject[0] == '前' else self.all[-k:])

    def compound(self, t, unit):
        rel = DIRECT.fullmatch(t)
        if rel:
            if not rel[1] and len(self.current) != 1:
                self.hold('请指定比较的主测点')
                return True
            left, right = int(rel[1]) if rel[1] else self.current[0], int(rel[2])
            if self.source([left, right], self.raw):
                side = rel[4]

                def distance(i):
                    a, b, x = self.values[i]
                    return abs(x - (a if side == '下限' else b))

                dl, dr = distance(left), distance(right)
                self.add(
                    '到界限距离比较',
                    t,
                    f'M{left:02} 距{side} {fmt(dl)}，M{right:02} 距{side} {fmt(dr)}',
                    dl > dr if rel[3] == '远离' else dl < dr,
                    left,
                    referencePoint=right,
                )
                self.current = [left]
            return True
        implied = re.fullmatch(r'(比|较)m(\d+)(?:的读数)?(?:大|小|高|低|多|少|厚|薄|长|短).+', t)
        if implied:
            if len(self.current) != 1:
                self.hold('请指定比较的主测点')
                return True
            left = self.current[0]
            if not super().compound('m' + str(left) + t, unit):
                self.hold('请明确两个测点的比较值和单位')
            self.current = [left]
            return True
        ep = ENDPOINTS.fullmatch(t)
        if ep:
            ids = self.selected(ep[1])
            sides = re.findall('[上下]限', ep[2])
            if len(ids) != len(sides) or len(set(ids)) != len(ids):
                self.hold('端点与测点数目不符，需逐项对应')
            elif self.source(ids, self.raw):
                for i, side in zip(ids, sides):
                    self.group([i], '触' + side, True)
                self.current = ids
                self.pair = ids if len(ids) == 2 else []
            return True
        gap = re.fullmatch(
            r'(?:这|上述)?(?:两点|二者|两者|两个测点|两行)(?:的)?(?:实测值?|读数|测量值)?(?:相差|差值为|差了)('
            + V
            + ')',
            t,
        )
        if gap:
            ids = self.pair if len(self.pair) == 2 else self.all if len(self.all) == 2 else []
            val = quantity(gap[1], unit)
            if not ids or val is None:
                self.hold('请查明差值单位和两个关联测点')
            elif self.source(ids, self.raw):
                delta = abs(self.values[ids[0]][2] - self.values[ids[1]][2])
                self.add('两点绝对差', t, fmt(delta), val == delta)
            return True
        total = NONE_INSIDE.fullmatch(t)
        if total:
            if total[1] and int(idx(total[1])) != len(self.all):
                self.hold('需要指明统计的测点范围')
                return True
            self.active = self.all
            count = sum(a < x < b for a, b, x in self.values.values())
            self.add('严格限内数', t, f'{count}处严格限内', count == 0)
            return True
        listed = VALUES.fullmatch(t)
        if listed:
            vals = re.split('[、和与]', listed[2])
            if int(idx(listed[1])) != len(vals) or len(vals) != len(self.all):
                self.hold('无法把所有读数与原表逐项配对')
                return True
            suffix = re.search(UNIT + '$', vals[-1])
            for i, v in enumerate(vals, 1):
                if suffix and not re.search(UNIT, v):
                    v += suffix[0]
                self.group([i], '实测' + v, True)
            self.current = list(self.all)
            self.pair = list(self.all) if len(self.all) == 2 else []
            return True
        return super().compound(t, unit)

    def contextual(self, t, unit):
        t = re.sub(
            r'(?:不能|不应|不可|不得|禁止)(?:说成|当作|判为|记为|归为|看成|视作)(?:严格)?限内',
            '并非限内',
            t,
        )
        t = re.sub(r'(?:不属(?:于)?|并非|未见|而非|并未)(?:发生|出现)?越限', '未越限', t)
        t = t.replace('属触限未越限', '触限且未越限')
        t = re.sub(r'(?<!不)(?:往上)?冒了(?=\d)', '高于上限', t)
        t = re.sub(
            r'(?:虽|尽管)?(?:只|仅)差(' + V + r')(?:仍然|仍|也)(?:属|是|算)越限', r'越限\1', t
        )
        t = re.sub(r'(?:离|距)([上下]限)(?:就|还|只)差(' + V + ')', r'距\1\2', t)
        t = re.sub(r'(低于|高于|超出|超过)(' + V + r')([上下]限)(' + V + r')$', r'\1\3\2\4', t)
        t = re.sub(r'^m(\d+)居中$', r'm\1正中', t)
        t = re.sub(r'^(?:尺寸|轴长)?公差(?=为?\d)', '公差带宽度', t)
        return super().contextual(t, unit)

    def clause(self, raw, unit='mm'):
        if re.search('[:：](?:前|后).{1,5}分别', raw):
            a, b = re.split('[:：]', raw, maxsplit=1)
            if VALUES.fullmatch(anchor(a)):
                self.clause(a, unit)
                self.clause(b, unit)
                return
        super().clause(raw, unit)


# Only whole, non-assertive clauses may be treated as plans. Adjacent assertions
# continue through review. Numbers and point references retain their own scope.
PENDING = re.compile(
    '|'.join(
        [
            r'(?:本件|本单|本首件|整批|本批)?(?:没|并未|尚没|还没|暂不|不据此|不予|未)(?:有)?(?:放行|结案|流转|关闭|转序)(?:整批|本件|本批)?',
            r'(?:复测|复检|复验)(?:若|如|如果)(?:合格|通过|达标)',
            r'(?:仍|尚|还)?(?:需|须|应|要|必须)(?:经|待)?(?:主管|质量主管|负责人)?(?:评审|签批|复核|审批|签字)(?:后|通过后)(?:方可|才可|再)?(?:放行|交接|关闭|转序)',
            r'(?:复测|验证|校验|复验)(?:方案|计划)(?:已经|已)(?:确定|定|拟好|制定|完成编制)',
            r'(?:复测|复检|复验)(?:应|需|须|必须)(?:由|交给)(?:另|另外)?(?:一名|一个|其他|第二人|专人|独立|另一位|另一名|另一人|计量员|检验员|质检员|操作员|工程师|人员|部门|的){1,5}(?:执行|进行|实施|完成|负责)',
            r'(?:复测|复验)?(?:结果|数据)?(?:不论|无论)(?:是否合格|合格与否|通过与否)(?:都|均|也)(?:应|要|需|须)(?:记录|留档|保存)',
            r'(?:目前|当前|现在|本次|暂时)?(?:没|没有|无|未有|未|尚无)(?:调整|执行|数据|结果|复测|复验|验证|记录|独立|或|可报|报告|签字){1,6}',
            r'(?:本件|本单|这件|这单|该件|这报告|报告|本首检记录)?(?:还在|正|先|仍|暂时|仅供)?(?:挂起|挂着|暂扣|等审核|关不掉|评审参考|待实施|等审批)',
            r'(?:首件|首检|首检结果|首检表|本表|本表格|数据|现有证据|现有数据|这张首检表)(?:本身)?(?:只|仅)(?:能)?(?:限于|说明|代表|看|反映|证明)(?:本件|这一件|首件)(?:情况|状态|首检表|数据)?',
            r'(?:不臆测|正[在]?排查|不敢乱下结论|还得查|等查|还得核实|原因分析刚启动|结果谁也不知道|不给出合格结论|任何合格结论都缺乏依据|按判定规则|勿流入下工序|结果出来前不流转|不流入下道工序|转序另定)',
            r'(?:复测后如仍超差|复测确认超差后|视结果调整(?:参数)?|未经批准不调整|试切后重测|要不要调|由设备科评估制定频次|记录实测值|数据以原始表为准|用新数据判断改善效果)',
            r'(?:复测|复验)(?:时重点测|需覆盖|须覆盖|时核对)(?:m\d+|、|和|与|个|[一二三四五六七八九十两0-9]|测点|点|行)+',
            r'(?:提议|建议)(?:把|将|按)?[^已过完]{1,16}(?:记录|写入|增列|列入|纳入|标识|更新)[^已过完]{0,12}',
            r'(?:二者|两者|其余|另|剩余)?(?:两|二|三|四|五|六|\d+)?(?:个?测点|点|处)?(?:均|都)?(?:需|须|应)隔离复测',
            r'(?:没出结果前不往下转|触限不等于越限|复测仍越限则扩大范围|等这次处理完再议|经复测前)',
        ]
    )
)
OUTCOME = re.compile(
    r'(?:本单|现|本件|现已|予以|已经|主管|质量主管|经评审|最终|同意|已){0,4}(?:批准|签字批准|批准予以)(?:本件|本单|整批)?(?:出库|放行|转序|结案|关闭|交付)'
)
EFFECT = re.compile(
    r'(?:验证结论:|复验结论:|现已|确认|结论为|已确认|验证表明|验证结果:)?(?:措施|整改|调整|改善|纠正措施)(?:已|确实|均|已被证明)?(?:有效|奏效|见效|通过验证)|(?:尺寸|测量值|结果|读数)(?:已经|已)(?:稳定|恢复)(?:在|至|到)?(?:公差|带|中值|中心|正常|限内|附近|范围|内)*'
)
TASK = re.compile(
    r'(?:已|已经|现已)(?:明确)?(?:要求|通知|安排|责令|指示)(?:现场|当班|生产|立即|人员|车间|班组|操作工|操作员|质检员|主管|工人|技术员|工程师|检验员|进行|执行){0,5}(?:停机|停线|隔离|返工|返修|返检|全检|返厂|报废|重测|复测)'
)


def clauses(line, m):
    offset = 0
    for raw in previous_clauses(line, m):
        start = line.find(raw, offset)
        before = anchor(line[:start]) if start >= 0 else ""
        offset = start + len(raw) if start >= 0 else offset
        ref = re.search(r"(?:^|[,;。])m(\d+)(?:属|在|处于)?(?:严格)?限内,$", before)
        point = int(ref[1]) if ref else None
        a = anchor(raw)
        n = m.section
        if PENDING.fullmatch(a) and n != 2:
            point = None
            continue
        if n == 2 and re.fullmatch(
            r'(?:二者|两者|其余|另|剩余)(?:两|二|三|四|五|六|\d+)?(?:个?测点|点|处)?(?:均|都)?(?:需|须|应)隔离复测',
            a,
        ):
            continue
        if n == 3:
            if (
                re.fullmatch(r'(?:无需|不需|不用|无须)(?:隔离|复测|隔离复测)', a)
                and point in m.values
            ):
                lo, hi, x = m.values[point]
                if lo < x < hi:
                    m.raw = m._original = raw
                    m.active = [point]
                    m.add('点位处置', raw, '本点严格限内，整件仍遵循隔离要求', True, point)
                    continue
        why = None
        if n != 2 and (
            OUTCOME.fullmatch(a)
            or re.fullmatch('(?:报告|本单|工单)(?:已|已经|正式)?(?:关闭|结案)', a)
        ):
            why = '批准放行或关闭需要独立签认凭证'
        elif n in (5, 6, 7) and EFFECT.fullmatch(a):
            why = '效果定论需要复测原始数据或验证记录'
        elif n in (3, 5, 7) and TASK.fullmatch(a):
            why = '声称已下达处置指令，需提供执行或通知记录'
        if why:
            m.raw = m._original = raw
            m.active = []
            m.add('执行凭证', raw, why, False)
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
