"""Predicate-local evidence requirements. Plans never count as execution evidence."""

from frames13 import WORDS, Claim, Span, split
from language12 import clauses

KINDS = {
    'teach': '学习 培训 宣贯 授课 交底 培训会 讲解 考核',
    'archive': '归档 留档 签到 存档 签到表 签收 登记造册 备案',
    'retest': '复测 验证 复量 重新测量 复验 复查 重检 复检 复核',
    'release': '移交 流入下序 发出 发货 下转 入仓 投产 批准放行',
    'schedule': '安排 排期 列入计划 排程 预约 预定 方案 方式',
    'missing': '未出 未回 空缺 空白 暂缺 未到 欠缺 不足以 不足 缺乏 缺少 未提供 未取得 暂无 尚无 尚缺 没有',
    'hold': '暂停 暂缓 禁止 不予 不许 不得 暂停使用 不准 不应 不可 不允许 不同意',
    'waive': '免除 免去 免做 免检 无需 不需 不用 无须 不必 取消 免复检 免复测 省略',
    'future': '后续 另行 即将 将 将要 将由 拟于 待',
    'assertion': '确系 确为 认定 已确认 已查实 已确定 属实 确证 确定 已查明 确认了 查明确系',
    'object': '已加工件 在制品 加工件 待检件',
    'meta': '草案 草稿 初稿 暂存 报告 记录 单据 表格 资料 文件 原稿',
    'stay': '留存 观察 关注 保留 暂存 暂放 开启 跟踪',
    'event': '组织 发放 发布 发布了 实行 编入 纳入 写入 修订 修正 送检 改善 返工 返修 更换 换刀 返磨 修磨 修整 装夹 调机 校准 清理 修模 通知',
    'idea': '考虑 建议 设想 待查 排查 评估 研究 研判 视 核查 提醒 核实 调查',
    'lot': '全数产品 货批 全批 本批 该批 整批 所有产品 其他批次',
    'outcome': '通过 合格 符合要求 恢复正常 解决 达标 正常 有效 合乎要求 确认合格',
    'cause': '导致 造成 起因 引发 所致 引起 导致的 根因 原因 造成的 归咎',
}
LEX = WORDS | {w: k for k, v in KINDS.items() for w in v.split()}
WIDTH = max(map(len, LEX))
BLOCK = {'deny', 'missing', 'hold'}
PROJECT = {
    'pending',
    'future',
    'later',
    'idea',
    'ask',
    'condition',
    'hyp',
    'question',
    'intent',
    'schedule',
}
ACT = {'retest', 'release', 'control', 'teach', 'archive', 'process', 'event', 'approval'}
CONFIRMED = {'done', 'finish', 'assertion'}


def classify(c, n, table):
    r = c.roles
    items = [w for w in c.tokens if w.role != 'text']

    def proof(kind, msg, ok=True, ids=()):
        return Claim(c.text, tuple(ids), kind, ok, msg, not ok, '段落语境与首检证据')

    if not items:
        return

    def prev(k):
        p = c.previous
        return bool(p and p.roles & k)

    # Negative evidence in an embedded clause must not cancel a later conclusion.
    def governed(w, roles):
        return any(t.role in roles and t.pos < w.pos for t in items)

    if n == 4 and r & CONFIRMED and (r & {'cause', 'blame'} or prev({'cause', 'blame'})):
        w = c.words(*CONFIRMED)[-1]
        if not governed(w, BLOCK | PROJECT) and not r & {
            'ask',
            'question',
            'hyp',
            'prior',
            'after',
            'pending',
            'future',
            'idea',
            'condition',
        }:
            return proof('因果断言', '归因或责任被写为已确认，首检无独立调查或验证凭证', False)
    if (
        n in (5, 6, 7, 8)
        and r & {'teach', 'archive', 'event', 'retest', 'release'}
        and r & {'done', 'finish'}
    ):
        w = c.words('done', 'finish')[0]
        if not r & (BLOCK | PROJECT | {'prior', 'after', 'override'}) and not prev({'condition'}):
            if 'teach' in r and (r & {'archive', 'finish'} or n == 7 and 'done' in r):
                return proof('培训记录', '已实施培训、学习或签到需提供独立证明', False)
            if 'retest' in r and r & {'outcome', 'assertion'} and 'first' not in r:
                return proof('验证结论', '独立复测及其结果须提供复测原始记录', False)
    if n in (3, 6) and 'waive' in r and r & {'retest', 'control', 'waive'}:
        w = c.words('waive')[0]
        if not r & (
            BLOCK | {'ask', 'question', 'hyp', 'condition', 'prior', 'after', 'later', 'pending'}
        ):
            ids = c.ids
            if (
                not ids
                and c.previous
                and (r & {'reference', 'all'} or prev({'control'}))
                and not r & {'other'}
            ):
                ids = c.previous.ids
            if (
                ids
                and set(ids) <= table.rows.keys()
                and any(i in table.edge + table.out for i in ids)
            ):
                if r & {'retest', 'control'} or '复' in w.text:
                    return proof('豁免范围', '指定测点含触限或越限，不能豁免隔离复测', False, ids)
    if (
        n == 3
        and not table.out
        and not table.edge
        and not r
        & {'done', 'release', 'assertion', 'lot', 'approval', 'ability', 'size', 'finish', 'id'}
    ):
        if 'waive' in r and 'control' in r:
            return proof('处置范围', '全表严格限内，不强制隔离，仍待审批')
        if (
            {'stateOut', 'stateEdge', 'deny'} <= r
            and len(c.words('deny')) == 1
            and c.words('deny')[0].text == '无'
            and not r & {'and', 'override', 'count'}
        ):
            return proof('状态汇总', '全表无越限或触限点')
        if (
            'stateIn' in r
            and 'all' in r
            and not r & {'deny', 'waive'}
            and len(c.words('count')) == 1
            and c.words('count')[0].value == len(table.rows)
        ):
            return proof('全表状态', '原表全部点严格限内')
    if 'release' in r:
        acts = c.words('release')
        w = acts[-1]
        if len(acts) != 1 or r & {'done', 'assertion', 'waive', 'ability', 'size', 'archive'}:
            return
        if (
            n == 3
            and r >= {'future', 'retest', 'confirm'}
            and not r & {'done', 'finish', 'ability', 'deny', 'assertion'}
            and c.words('future')[0].pos > w.pos
            and c.words('future')[0].text == '待'
        ):
            return proof('审批未决', '尚待复测确认')
        if 'override' in r and not (
            len(c.words('override')) == 1
            and c.words('override')[0].text in ('直接', '仍')
            and not r & {'retest', 'approval'}
        ):
            return
        if 'hold' in r and governed(w, {'hold'}):
            return proof('限制动作', '原句限制流转，不构成审批或已执行的证明')
        if any(s in c.text for s in ('未经', '未获', '没经', '未得到', '未取得')):
            return
        if (
            'deny' in r
            and not r & {'missing', 'hold'}
            and len(c.words('deny')) == 1
            and governed(w, {'deny'})
            and not r & {'retest', 'outcome', 'approval', 'control', 'and', 'finish'}
        ):
            return proof('否定授权', '明确否定放行或转序，未据此推断执行')
        if 'future' in r and 'approval' in r and not r & {'outcome', 'finish'}:
            return proof('审批未决', '仍需完成前序确认')
        return
    if 'lot' in r and r & {'outcome', 'good'}:
        if r & {'confirm', 'assertion'}:
            w = c.words('confirm', 'assertion')[0]
            if (
                governed(w, {'missing', 'hold', 'deny'})
                and not r & {'override', 'and', 'done', 'ability'}
                and not c.words('deny')[1:]
            ):
                return proof('否定外推', '明确表示当前证据不足以确认批次结论')
        return
    if 'size' not in r and not r & {'approval', 'release', 'outcome', 'done', 'assertion', 'finish'}:
        if r & {'future', 'pending'} and r & {'inspect', 'confirm'}:
            return proof('待决事项', '仍待后续检查与判定')
        if (
            'deny' in r
            and len(c.words('deny')) == 1
            and r & {'meta', 'proof', 'result'}
            and not r & {'override', 'and'}
        ):
            return proof('证据缺失', '未主张已有证据')
    if (
        'size' in r
        or 'id' in r
        and r & {'stateEdge', 'stateOut', 'stateIn', 'hi', 'lo', 'up', 'down'}
    ):
        return
    if 'retest' in r and 'schedule' in r and 'process' in r and 'deny' in r:
        if governed(c.words('process')[-1], {'deny'}) and not r & {'outcome', 'assertion', 'finish'}:
            return proof('排程与执行', '已排程，执行仍被否定。排程不等于完成')
    if (
        'retest' in r
        and 'after' in r
        and 'finish' in r
        and not r & {'done', 'outcome', 'assertion', 'ability'}
    ):
        if c.words('finish')[0].pos < c.words('after')[0].pos:
            return proof('条件时序', '复测完成是后续动作的前提，尚未声称已完成')
    if r & CONFIRMED or r & {'waive', 'outcome', 'blame', 'cause', 'lot', 'override'}:
        return
    if r & {'missing'} and r & {'result', 'retest', 'meta', 'proof', 'approval'}:
        return proof('资料状态', '明确表示没有结果或缺少记录')
    if 'retest' in r and r & {'schedule', 'future', 'later', 'idea', 'pending'}:
        return proof('验证计划', '计划或方法说明，不能作为实测结果')
    if r & {'stay'} and not r & {'control', 'approval', 'retest'}:
        return proof('记录与观察', '保留资料、观察或跟进，不作状态确认')
    if r & {'event', 'control', 'inspect'} and r & {'future', 'later', 'pending', 'idea'}:
        return proof('待办事项', '仅表示待查或建议的动作')
    if (
        r & {'event', 'control', 'inspect'}
        and prev({'pending', 'idea', 'condition', 'future', 'later'})
        and n == 5
        and not r & {'agent', 'retest'}
    ):
        return proof('延续计划', '同一句中延续前项的整改建议')


def resolve(line, n, t):
    results = []
    for c in clauses(line, LEX, WIDTH):
        f = Span(c)
        results.append(f)
        check = classify(c, n, t)
        if check:
            f.checks.append(check)
    return results
