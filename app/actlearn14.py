import re, math, collections


def grams(t):
    s = '^' + ''.join(c if not c.isdigit() else '0' for c in t if not c.isspace()) + '$'
    for n in range(1, 4):
        for i in range(len(s) - n + 1):
            yield s[i : i + n]


def feature(t, n):
    yield from grams(t)
    for c in t:
        yield 'D' + str(n) + '_' + c
    for j in (1, 2, 3):
        yield 'first' + t[:j]
        yield 'last' + t.strip('。；.！')[-j:]
    for clause in re.split('[，。；,;！？]', t):
        if not clause:
            continue
        for label, tokens in CLASSES.items():
            for token in tokens:
                if token in clause:
                    yield '@' + label
                    yield '@' + str(n) + label
                    yield '@' + label + ('1' if clause.startswith(token) else '2')
                    break


CLASSES = {
    k: v.split()
    for k, v in {
        'completed': '已经 已经 已 了 好了 过了 通过 全都 完成 办妥 结束 落实 到位 确定 证实 查明 排除 认定 发现 验收 更换 合格 造成 所致 确实 检出 已知',
        'time': '今天 昨 早上 早就 刚刚 刚 先前 目前 下午 上周 周一 上次 当班 早班 晚班 交班 交接 此时 当时 现场',
        'planned': '须 建议 拟 请 后续 打算 计划 待 还得 再考虑 安排 下一步 先 可考虑 预备 准备',
        'condition': '若 如 假设 也许 是不是 可能 怀疑 暂 按要求 有待 要是 疑似 假如 需 要求 视情况 考虑 或许 恐怕 才 能否 吗',
        'deny': '没 无 暂无 不 未 别 禁止 尚未 不准',
        'evidence': '原表 记录 留存 证据 依据 附件 复测单 签字栏 结果 尚缺',
        'lot': '件 批 整批 客户 客诉 抽样 反馈 退货 全数 其余',
        'permission': '同意 批准 签 允许 放行 转序 交付 出货 结案 关闭',
        'cause': '归 责任 导致 引起 原因 根因 归咎 造成 就是 根子 证明',
        'retest': '重新 测 试 验 量 重做',
    }.items()
}


def prob(s, n, model):
    tf = collections.Counter(feature(s, n))
    norm = dot = 0
    for k, v in tf.items():
        if k not in model['tokens']:
            continue
        idf, coef = model['tokens'][k]
        value = (1 + math.log(v)) * idf
        dot += coef * value
        norm += value * value
    return 1 / (1 + math.exp(-model['bias'] - dot / math.sqrt(norm or 1)))


from pathlib import Path
import json
from functools import lru_cache
from review12 import RISK
from scope14 import flags


@lru_cache(maxsize=1)
def trained():
    return json.loads((Path(__file__).resolve().parents[1] / 'scripts/events14.json').read_bytes())


def affirm(s, n, p):
    for c in re.split('[，,。;；!?？！]', s):
        if not c:
            continue
        if flags(
            c,
            '也许 可能 或许 恐怕 若 如果 假设 假定 疑似 待查 猜测 怀疑 估计 看来 像是 尚需 有没有 会不会 是否 不能 不要 请 建议 安排 拟 暂不 无法 没有 暂无 并没 否认 还需 之前 之后 过后 了再 未知 已知 预留 计划 准备 需要 待核 待复 待确认',
        ):
            continue
        if c.startswith(
            (
                '无',
                '别',
                '未',
                '待',
                '等',
                '如',
                '不',
                '没',
                '需',
                '尚',
                '先',
                '要是',
                '只要',
                '再',
                '可能',
                '一旦',
                '确保',
                '可考虑',
                '建议',
                '应',
            )
        ):
            continue
        past = flags(
            c,
            '已经 已 业已 了 做完 过了 结束 实施 到位 完毕 成立 认定 证实 坐实 确实 确定 明确为 属于 就是 全部合格 认责 承诺 实测结果 现场确认 昨晚 早上 刚刚 放行 结案',
        )
        if (
            n == 4
            and flags(c, '有关 导致 造成 所致 引起 导致 引发 根源 根子')
            and not flags(c, '不 尚 难 核实 待 确认下 说不 或 排查 吗 未 查 与否')
        ):
            if p > 0.40 or flags(c, '确为 证实 就是 认定 实为'):
                return True
        if (
            past
            and p >= 0.59
            and not flags(c, '要等 还要 但是要 才能 未能 以前 待签 之前 无需 不得 已有的 尚未 不了')
        ):
            return True
        if (
            n == 6
            and flags(c, '测 试 验 量')
            and flags(c, '证明 表明 显示 达标 恢复 符合 管用 过关 好了 全部合格')
            and not flags(c, '以便 核实 确认是否 期望 达标后 达标再 才')
        ):
            return True
        if (
            n in (1, 8)
            and p > 0.52
            and flags(c, '签字 批准 承诺 通过 完成 认责 盖章')
            and not flags(c, '等 才 前 后 应 可 需 再')
        ):
            return True
    return False


def learned(draft):
    model = trained()
    for n, s in enumerate(draft, 1):
        if n == 2 or any(x in s for x in '“”‘’「」"？?'):
            continue
        p = prob(s, n, model)
        if affirm(s, n, p):
            yield dict(
                section=n,
                field='执行状态核证',
                scope=[],
                point='',
                quote=s,
                claim=s,
                source='动作分类与实际时态分析',
                actual='疑似已执行、已确认或外推情况，须另附原始记录以核实',
                verdict=RISK,
                authority='speech',
                score=round(p, 4),
            )
