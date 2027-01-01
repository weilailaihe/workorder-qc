"""Speech-act layer. Extract only completed events. A numerical negation need not negate sampling."""

from language12 import clauses, clean
from speech13 import D as BASE
from review12 import RISK
from language12 import count

LEX = BASE | {
    word: tag
    for tag, terms in {
        'realized': '已经 已 业已 现已 早已 刚刚 昨日 昨天 今早 当场 刚才 刚 昨晚 曾 实际',
        'organize': '组建 组队 成立 集合 到场 出席 到会 到齐 到岗 参会 签到 到位 会签 碰头 列席 出勤 到达',
        'authorization': '批准 批 准许 同意 许可 盖章 签字 批复 批示 通过 同意放行 认可 准予 签署 审批 核准 签批 结案 关闭 归档',
        'implement': '铺开 实施 部署 落实 推行 作业 执行 更新 发布 张贴 同步 推广 启用 下发 换用 交底 宣贯 发放 培训 受训 覆盖 生效',
        'verified': '复测值 复验值 复测结果 复检结果 复验结果 二次测量 复测 复量 复验 复检',
        'consequence': '一样 相符 无变化 吻合 不变 未变 相等 相同 有效 达到 一致 没变 合格 恢复 降至 相差',
        'population': '样本 样件 抽检 批量 多件 连续 连着',
        'observations': '测得 测出 量出 波动 极差 均值 平均值 读数 不良 超差 检出',
        'prospect': '待 将 拟 将于 计划 预计 申请 假设 要求 规定 必须 需要 请 须 可能 先要 后再 后方 如 若 即使 只要 建议 考虑 查明后 之前 以后',
        'denial': '无 没有 还没 未 不 没 尚未 未曾 缺少 不得 不能 无从 未必 不算 没法 暂无 未经 不承认 并未',
        'investigation': '是否 能否 可能性 有待 怀疑 确认一下 核对 查询 查看 查验 核实 核查 再查 比对 看看 待查 调查 讨论',
        'condition': '假如 如果 如 若 一旦 才能 可否 才 方能 才可 的话 除非 条件 以便 必要时 是否',
        'finished': '完毕 完成 了 办妥 过了 结束 完成了 全部完成',
        'citation': '模板 例子 字样 问题 说法 句子 文字 字段 培训题 举例 选项',
    }.items()
    for word in terms.split()
}
W = max(map(len, LEX))
INHIBIT = {
    'denial',
    'investigation',
    'condition',
    'prospect',
    'hyp',
    'question',
    'ask',
    'prior',
    'future',
    'missing',
    'idea',
    'pending',
    'plan',
    'schedule',
    'intent',
    'hold',
    'citation',
    'after',
    'later',
}
TYPES = {
    1: ('organize', '成员到场与分工'),
    3: ('authorization', '遏制授权'),
    5: ('implement', '纠正实施'),
    7: ('implement', '预防落实'),
    8: ('authorization', '结案与签认'),
}


def factual(line, n):
    if any(c in line for c in '“”「」‘’"？?'):
        return
    for c in clauses(clean(line), LEX, W):
        r = c.roles
        prev = c.previous.roles if c.previous else set()
        if (
            n == 6
            and {'population', 'observations'} <= r
            and '件' in c.text
            and not r & (INHIBIT - {'denial'})
        ):
            prefix = c.text.split('件')[0]
            if (
                prefix
                and prefix[-1] in '两二三四五六七八九十23456789'
                and all(w.pos > c.words('population')[0].pos for w in c.words('denial'))
            ):
                yield c.text, '多件样本统计'
        if r & INHIBIT or prev & {'condition', 'hyp', 'prospect'} and 'realized' not in r:
            continue
        if n in TYPES:
            event, why = TYPES[n]
            if event in r and r & {'realized', 'finished'} and not r & {'follow', 'request', 'reject'}:
                time = c.words('realized')
                if time and time[0].pos > c.words(event)[-1].pos and 'finished' not in r:
                    continue
                yield c.text, why
        if (
            n == 6
            and 'verified' in r
            and 'consequence' in r
            and not r & {'next', 'modal', 'ability', 'follow', 'pending', 'basis', 'approval'}
        ):
            if c.words('verified')[0].pos < c.words('consequence')[-1].pos:
                yield c.text, '复验结果'


def occurrences(draft):
    for n, line in enumerate(draft, 1):
        if n == 2:
            continue
        for phrase, field in factual(line, n):
            yield dict(
                section=n,
                field=field,
                claim=phrase,
                quote=phrase,
                point='',
                source='仅提供单件首检表',
                scope=[],
                actual=field + '被表述为既成事实，需要另附凭证',
                verdict=RISK,
                authority='event',
            )
