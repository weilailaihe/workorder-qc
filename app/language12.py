"""Bounded lexical analysis. No sentence templates or dependency on report identifiers."""

from dataclasses import dataclass
from decimal import Decimal
import unicodedata

# Domain primitives. The operators compose independently of section and vocabulary order.
LEX = {
    'hi': '上限 上界 上公差 最大值',
    'lo': '下限 下界 下公差 最小值',
    'edge': '触限 触边 临界点 端点 边界 界限',
    'transform': '加 减 增 增加 减去 加上 再加 上调 下调 扣 扣除 缩小 变动 增长 扩大 放大 提高 降低',
    'tolerance': '公差 公差带',
    'both': '两端 上下限',
    'out': '超差 越限 超限 越界 出界',
    'in': '限内 区间内 公差带内 范围内',
    'up': '高于 高出 大于 超过 超出 超 高 大 多 上偏 偏高 偏大 偏长',
    'down': '低于 低出 小于 低 偏低 偏小 偏短 下偏 少',
    'eq': '等于 恰到 刚到 压在 压着 压 碰到 碰 到达 抵达 达到 达 抵 到 持平 相等 贴着 触 取到',
    'gap': '相差 差值 偏差 越限量 超差量 差额 差 距离 距 余量',
    'observed': '实测 实际值 读数 实测值 量得 测得',
    'pair': '分别 依次 逐一 各自',
    'all': '都 皆 全部 一律 整体 均 所有 全数',
    'other': '其余 余下 剩余 其它 其他',
    'range': '至 到达区间 ~ —',
    'approx': '约 大约 大概 左右 接近 临近 靠近 贴近 明显 较大 较小 极小 轻微 稳定 略 过大 很小 分散',
    'opp': '相反 异向 不一致 并存 两侧',
    'sequence': '先 优先 率先 提前 事先',
    'time': '尚 至今 迄今 目前 还',
    'deny': '非 尚未 尚无 未经 未有 没有 没 不 并未 并非 还未 暂无 无 未 未曾 不能 不可 不得 禁止 不允许 不准 勿 别 不足 无法 未见 未发现 不构成 不应 暂停 暂停使用',
    'pending': '待 等待 尚待 暂缓 需 须 需要 应当 应 拟 计划 拟定 考虑 建议 打算 欲 申请 准备 要 排期 初定',
    'draft': '草稿 稿件 初稿 草案 过程稿 初版 草拟 拟稿 暂稿 未完成稿',
    'proof': '依据 凭证 签字 记录 资料 数据 证明 凭据 明细',
    'condition': '前提 条件 门槛 要求 如 若 如果 只有 才能 必须 一旦 假如',
    'prior': '之前 以前 前',
    'after': '之后 以后 后 方可 再 届时',
    'release': '放行 交付 转序 流转 转下道 关闭 结案 入库 出货 通过',
    'approval': '批准 审核 审评 审核确认 审批 签批 签认 签核 签署 会签 核准 签发 签名 批复 评审',
    'confirm': '确认 判定 认定 断定 保证 视作 视为 可判定 证明了 确定 证实 判断',
    'retest': '复测 复验 复检 验证 重测 复量 重检',
    'control': '隔离 遏制 处置 复查 标识 存放 暂存 补齐 补充 补 办理 培训 整改 留置',
    'process': '执行 实施 检查 加工 调整 生产 记录在案 处理 取件 使用',
    'inspect': '核查 核实 核对 调查 复核 排查 检查 检验 查 看看 看 查证 确认一下',
    'ask': '是否 是不是 有无 能否 可否 为何 原因待查 要不要',
    'hyp': '可能 疑似 或许 疑 怀疑 估计 推测 也许 假设 或涉 八成 初步',
    'done': '准予 正式 获批 已经 现已 均已 已 实际上 确已 曾 完成 完毕 落实 生效 达成 确认了 查明 属实 通过了 同意 获得 接受 实施了',
    'turn': '但是 然而 不过 但是又 但 却 反而 只是 仍然 反之 实则 实际上',
    'and': '并且 而且 且 同时 并 又 以及',
    'or': '或 或者',
    'cause': '原因 归因 根因 造成 源于 导致 引起 所致',
    'blame': '负责 责任 过错 归责 担责',
    'agent': '操作员 供应商 操作工 员工 客户 工人 师傅 班组 检验员 质检员 人员 设备 工艺 量具 机器 机床 工装',
    'whole': '整件 本件 该件 整个 首件 本产品',
    'lot': '整批 全批 本批 该批 批量 各批 批次 同批 两批 这批',
    'good': '合格 达标 满足要求 符合要求 无风险 全好 合格品 无异常 正常',
    'local': '仅 只 单个 单一 单次 唯一 本次',
    'ability': '可 可以 能够 允许 能',
    'absence': '不全 为空 缺失 空白 不足以 缺少',
    'compare': '相比 比 较',
    'result': '结果 结论 情况 状态',
    'first': '首检 原表 首检表 原始表',
    'point': '点 处 测点 点位 行 位置 孔',
    'waive': '无需 不需 不用 不必 免去 免于 免除 无须 免检 豁免',
    'unsupported': '丝 忽 英寸 inch 公分 毫厘 英尺 ≥ ≤ ≈ > < ±',
    'intent': '目标 名义 基准 预计 预期 期望 避免 设想 设定 预设',
    'override': '即 就 便 便可 依旧 擅自 仍 仍可 仍然可以 仍旧 照常 依然 直接 自行 即可 也能 也可 也已 继续',
    'zero': '空 缺',
}
UNITS = {'毫米': 1000, '厘米': 10000, '微米': 1, 'mm': 1000, 'cm': 10000, 'μm': 1, 'um': 1}
WORDS = {word: k for k, words in LEX.items() for word in words.split()}
WORDS.update({x: 'unit' for x in UNITS})
WORDS.update({x: 'break' for x in ',;。!?：:\n'})
WIDTH = max(map(len, WORDS))
CN = '零一二三四五六七八九十两〇'
COUNT_UNIT = ('个测点', '测点', '点位', '个点', '号点', '位置', '点', '行', '处', '孔', '片', '项')


def count(s):
    s = s.replace('两', '二').replace('〇', '零')
    if s.isascii() and s.isdecimal():
        return int(s) if len(s) <= 6 else None
    if not s or any(x not in CN for x in s):
        return None
    if '十' in s:
        left, _, right = s.partition('十')
        if len(left) > 1 or len(right) > 1 or '十' in right:
            return None
        return (CN.index(left) if left else 1) * 10 + (CN.index(right) if right else 0)
    if len(s) == 1:
        return CN.index(s)
    return None


@dataclass(frozen=True)
class Word:
    role: str
    text: str
    pos: int
    end: int
    value: object = None


def clean(s):
    out = []
    for char in unicodedata.normalize('NFKC', s).lower():
        if char.isspace() and char != '\n':
            if out and out[-1].isdecimal():
                out.append(' ')
        else:
            if out and out[-1] == ' ' and not char.isdecimal():
                out.pop()
            out.append(char)
    return ''.join(out).strip()


def word_at(text, i, lexicon=WORDS, width=WIDTH):
    c = text[i]
    n = len(text)
    if c in 'm第' or text.startswith(('测点', '点位'), i):
        j = i + (1 if c in 'm第' else 2)
        k = j
        while k < n and (text[k].isdecimal() or text[k] in CN):
            k += 1
        if k > j and not text.startswith(('.', '号机', '号线', '机', '线'), k):
            point = count(text[j:k])
            ext = next((s for s in COUNT_UNIT if text.startswith(s, k)), '')
            if point is not None and (c != '第' or ext or text.startswith(('、', '与', '和'), k)):
                end = k + len(ext)
                return Word('id', text[i:end], i, end, point)
    if '0' <= c <= '9' or c in CN:
        j = i + 1
        if c in CN:
            while j < n and text[j] in CN:
                j += 1
        else:
            while j < n and '0' <= text[j] <= '9':
                j += 1
            if j + 1 < n and text[j] == '.' and '0' <= text[j + 1] <= '9':
                j += 1
                while j < n and '0' <= text[j] <= '9':
                    j += 1
        raw = text[i:j]
        unit = next((s for s in UNITS if text.startswith(s, j)), '')
        if c not in CN and (unit or '.' in raw):
            end = j + len(unit)
            return Word('size', text[i:end], i, end, Decimal(raw) * UNITS.get(unit, 1000))
        ext = next((s for s in COUNT_UNIT if text.startswith(s, j)), '')
        if ext and count(raw) is not None:
            return Word('count', text[i : j + len(ext)], i, j + len(ext), count(raw))
    for j in range(min(n, i + width), i, -1):
        w = text[i:j]
        if w in lexicon:
            return Word(lexicon[w], w, i, j)
    return Word('text', c, i, i + 1)


def scan(s, lexicon=WORDS, width=WIDTH):
    i = 0
    while i < len(s):
        w = word_at(s, i, lexicon, width)
        yield w
        i = w.end


@dataclass(frozen=True)
class Clause:
    text: str
    tokens: tuple
    previous: object
    separator: str

    def words(self, *kinds):
        return [w for w in self.tokens if w.role in kinds]

    @property
    def roles(self):
        return {w.role for w in self.tokens}

    @property
    def unresolved(self):
        return any(
            (
                w.role == 'unsupported'
                or (w.role == 'text' and w.text.isdecimal())
                or (w.role == 'size' and w.value != int(w.value))
            )
            for w in self.tokens
        )

    @property
    def ids(self):
        return [w.value for w in self.tokens if w.role == 'id']


def clauses(line, lexicon=WORDS, width=WIDTH):
    text = clean(line)
    part = []
    prior = None
    delimiter = ''
    for tok in scan(text, lexicon, width):
        if tok.role in ('break', 'turn'):
            if part:
                prior = Clause(text[part[0].pos : part[-1].end], tuple(part), prior, delimiter)
                yield prior
                part = []
            if tok.text != ',':
                prior = None
            delimiter = tok.text
        else:
            part.append(tok)
    if part:
        yield Clause(text[part[0].pos : part[-1].end], tuple(part), prior, delimiter)


def scope(c):
    """Classify acts by their governing operators. Silence is unknown, never approval."""
    roles = c.roles
    actions = {'approval', 'control', 'release', 'process', 'retest', 'confirm', 'inspect'}
    events = [w for w in c.tokens if w.role != 'text']
    ops = [w.role for w in events]
    complete = any(w.role == 'done' and w.text not in ('完成', '完毕') for w in events)
    if c.unresolved:
        return 'unknown'
    if 'waive' in roles:
        return 'mixed'
    if 'override' in roles or 'turn' in roles or complete or 'blame' in roles:
        return 'assert'
    if 'draft' in roles and not (roles & actions or 'good' in roles):
        return 'metadata'
    if 'size' in roles:
        return 'fact'
    if 'id' in roles and not (
        'pending' in roles
        and roles & {'control', 'retest'}
        and not roles & {'out', 'edge', 'in', 'waive', 'release', 'good', 'deny', 'done', 'confirm'}
    ):
        return 'fact'
    if 'cause' in roles or 'blame' in roles:
        return 'assert'
    if (
        'condition' in roles
        and events[0].text in ('如', '若', '如果', '一旦', '假如')
        and 'retest' in roles
        and not roles & {'release', 'good', 'done'}
    ):
        return 'condition'
    if (
        'condition' in roles
        and 'release' in roles
        and not roles & {'good', 'ability', 'override'}
        and c.words('condition')[0].text in ('前提', '条件', '门槛', '要求')
    ):
        return 'condition'
    if 'deny' in roles:
        k = ops.index('deny')
        if 'pending' in roles and 'release' in roles:
            return 'mixed'
        if 'ability' in ops[k:]:
            return 'mixed'
        if (
            'release' in ops[k:]
            and 'retest' in ops[k:]
            and ops.index('retest', k) < ops.index('release', k)
        ):
            return 'mixed'
        if (
            'release' in ops[k:]
            and 'approval' in ops[k:]
            and ops.index('approval', k) < ops.index('release', k)
        ):
            # Negation cannot cross a connector or license a subsequent act.
            a = events[ops.index('approval', k)]
            b = events[ops.index('release', k)]
            if a.end != b.pos or (events[k].text == '未经' and 'time' not in ops[:k]):
                return 'mixed'
        if 'release' in ops[k:] and ops.count('release') > 1:
            return 'mixed'
        if 'and' in ops[k:] and any(
            x in ops[ops.index('and', k) + 1 :] for x in ('confirm', 'release', 'good')
        ):
            return 'mixed'
        if (
            not set(ops[:k]) & {'confirm', 'good', 'release', 'done', 'blame'}
            and ops.count('deny') == 1
        ):
            if set(ops[k:]) & (actions | {'proof'}) and not (
                'done' in ops[k:] and 'release' in ops[k:]
            ):
                return 'deny'

    if 'after' in roles or 'prior' in roles:
        i = next(j for j, s in enumerate(ops) if s in ('after', 'prior'))
        before, after = set(ops[:i]), set(ops[i + 1 :])
        if 'done' not in before | after and not after & {'good', 'lot'}:
            if (
                'after' in roles
                and before & {'approval', 'retest', 'result', 'control', 'process'}
                and (after & (actions | {'proof'}) or not after)
            ):
                return 'condition'
            if (
                'prior' in roles
                and before & {'release', 'result', 'retest', 'approval'}
                and after & {'control', 'deny', 'pending'}
            ):
                return 'condition'
    if 'done' in roles or 'good' in roles:
        return 'assert'
    if roles & {'absence'} and roles & {'approval', 'proof', 'release'}:
        return 'absence'
    if 'pending' in roles and roles & actions:
        if 'release' in ops[: ops.index('pending')]:
            return 'mixed'
        if not (roles & {'release', 'lot', 'whole'} and 'ability' in roles):
            return 'pending'
    if 'inspect' in roles and roles & {'ability', 'ask', 'hyp'}:
        return 'investigate'
    if 'hyp' in roles or 'ask' in roles:
        return 'hypothesis'
    if 'first' in roles and 'local' in roles and not roles & actions:
        return 'limited'
    if 'local' in roles and 'observed' in roles and not roles & actions:
        return 'limited'
    if roles & {'approval', 'inspect'} and c.text.startswith('供'):
        return 'pending'
    return 'unknown'
