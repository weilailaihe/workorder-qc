"""Local pragmatic scopes: source vs mention, directive vs completed action."""

from actions13 import LEX
from language12 import clauses, clean
from frames13 import Span, Claim

D = LEX | {
    w: k
    for k, v in {
        'shortfall': '不足 缺少 空缺',
        'reporting': '字样 栏目 格 栏 填 写 例子 练习 问 说 填写 标题 样例 话 模板 选项 勾 引用 提问',
        'future': '等 宜 计划 待 将 待定 待查 需 须 应 请 应当 建议 想 可考虑 拟 打算 准备 希望 不妨 还得 再议 等待 如 要求',
        'uncertain': '有没有 是否 想查 明天 也许 可能 假如 若 难说 看不出 不清楚 说不准 不能确认 不能断定 尚待 不好说 假设 猜测',
        'check': '查 查验 核实 看看 看 核对 对照 检查 排查 观察 比对 记录 试试 确认 留意 对比 检验',
        'perfect': '了 做完 扣下 锁进 安装完毕 搞定 签过 办妥 完毕 执行完 过了 贴到',
        'past': '刚才 今早 昨晚 昨日 昨天 早已 先前 当时 上次 后来 刚刚 亲手 当场',
        'done': '已经 现已 已 确已 实际 早就',
        'response': '对应 相应 应用 响应',
        'operate': '改 调 装 装上 卸下 换 换成 更换 贴上 张贴 开启 打开 停用 停机 登记 修正 调整 校准 返修 处理 执行 发出 加工 锁 暂扣 放进 移至 放到 挂 拦下 扣下 上线 实施 组织 放入 拿走 送到 交接',
        'custody': '走 转 交付 进库 过站 入库 放行 出站 发 发货 送 往下送 交 转入 转序 流转 出货 转下工序',
        'repeat': '回到 又量 复测 复检 重测 重新 复验 再测 再量 重做',
        'sign': '签 签字 签到 签名 签核 签过 签署 盖章 落款 点头',
        'finish': '开完 完成 签收 关闭 结案 通过',
        'request': '拟议 计划 申请 安排 排期 建议 方案 讨论 征求',
        'modal': '能 可以 可 允许 同意 准许 许可 获准',
        'reject': '不 无 还没 未 未曾 没 没有 暂无 不许 不行 不必 禁止 不得 不应 不准 别 尚未 不用 不能 不可 勿 无须',
        'free': '免 免于 免做 免检 不用 无需 省掉 只需 豁免 不需 一律免 省去',
        'resultative': '一致 相同 一样 相符 合格 回归 恢复 一模一样 均好 正常',
        'transition': '照常 直接 就 继续 依旧 按原计划 提前 不等 先行',
        'fault': '归责 责任 造成 断定 根因 根子 祸根 出在 责任方 所致 排除 导致 引发 造成的 装反 发错 松动 带偏',
        'limitation': '无从 无法 不足以 不能据此 难以 看不出 不代表 缺少',
        'edge': '碰边 界线 贴线 触限 触边 压线',
        'plan': '留给 以便 待办 之前 之后 待补 条件 前提 方案 提议 安排 预留 打算 目的',
        'status': '结论 限于 留空 暂存 草稿 待补 资料 结果 依据 原始 报告 备注 空白',
        'all': '全 批 整批 全批 所有 全部 整件',
        'follow': '接下来 后续 再 另行 然后 下一步',
        'group': '各位 全员 人员 部门 班组 工艺 员工 供应商 操作工 主管 师傅 领班 班长',
        'contain': '隔离 暂扣 隔开 单放 标识 红牌 单独 拦下 复查 留置',
    }.items()
    for w in v.split()
}
WIDTH = max(map(len, D))


def mark(c, ok, kind, why):
    return Claim(c.text, (), kind, ok, why, not ok, '陈述范围')


def mentions(line):
    # Require explicit metalinguistic context outside a balanced quotation.
    chunks = []
    quote = False
    buffer = ''
    for ch in line:
        if ch in '“「‘' and not quote:
            quote = True
            buffer = ''
            continue
        if quote and ch in '”」’':
            quote = False
            chunks.append(buffer)
            buffer = ''
            continue
        if quote:
            buffer += ch
    if not chunks or quote:
        return set()
    seen = set()
    for v in chunks:
        for sentence in clean(line).split('。'):
            if v not in sentence:
                continue
            surrounding = sentence.replace(v, '')
            roles = {w.role for c in clauses(surrounding, D, WIDTH) for w in c.tokens}
            if (
                'reporting' in roles
                and roles & {'future', 'uncertain', 'plan', 'request'}
                and not roles & {'done', 'past', 'custody', 'assertion', 'perfect', 'sign', 'finish'}
            ):
                seen.add(v)
    return seen


def parse_event(c, n, t):
    r = c.roles

    def block(kind, msg):
        return mark(c, False, kind, msg)

    def safe(kind, msg):
        return mark(c, True, kind, msg)

    previous = c.previous.roles if c.previous else set()
    past = bool(r & {'done', 'past', 'perfect'})
    future = bool(
        r & {'future', 'plan', 'request', 'uncertain', 'condition', 'ask', 'prior', 'later'}
    )
    neg = bool(r & {'reject', 'limitation', 'missing', 'hold', 'deny'})
    if not r or c.unresolved:
        return
    if (
        n == 4
        and 'fault' in r
        and 'fault' in previous
        and not future
        and not neg
        and not previous & {'uncertain', 'future', 'reject', 'idea', 'limitation'}
    ):
        return block('连续归责', '从原因直接推到责任，缺少独立调查证据')
    if n == 6 and not neg and not future and not r & {'hyp', 'prior', 'intent'}:
        if ('repeat' in r and (r & {'past'} or any(w.text == '过' for w in c.tokens))) or {
            'after',
            'control',
            'observed',
            'perfect',
        } <= r:
            return block('复测完成', '已发生复测或宣称整改后取得数值，需独立记录')
    if 'hold' in r and 'sign' in r and not past and not r & {'transition', 'custody'}:
        return safe('暂缓签署', '并未声称已签字')
    if (
        n == 5
        and r >= {'prior', 'cause', 'done'}
        and not r & {'past', 'assertion', 'perfect', 'finish'}
        and all(w.text == '查明' for w in c.words('done'))
        and c.words('prior')[0].pos > c.words('done')[0].pos
    ):
        return safe('前置条件', '先查明原因是实施前提')
    if n == 5 and 'prior' in r and 'fault' in r and 'done' not in r and 'perfect' not in r:
        return safe('前置条件', '只规定实施前提，未确认归因')
    if (
        n == 1
        and (previous | r) & {'future', 'request'}
        and not r & {'sign', 'past', 'done', 'perfect', 'finish', 'custody'}
        and r & {'repeat', 'check', 'group'}
    ):
        return safe('岗位分工', '分配复验或记录任务')
    if (
        r & {'edge', 'repeat', 'contain'}
        and 'free' in r
        and not r & {'uncertain', 'condition', 'ask', 'future', 'prior', 'later', 'question'}
    ):
        if (
            ('edge' in r or 'edge' in previous) and t.edge or ('collect' in r or 'all' in r) and t.out
        ) and not r & {'hold', 'limitation'}:
            return block('处置豁免', '触限或越限点必须隔离复测，不能豁免')
    if not future and not neg and not r & {'after', 'question', 'intent', 'schedule'}:
        if (
            r & {'custody'}
            and r & {'transition', 'modal', 'past'}
            and ('lot' in r or 'all' in r or 'transition' in r and n in (3, 8))
        ):
            if not r & {
                'status',
                'proof',
                'follow',
                'check',
                'approval',
                'contain',
                'hyp',
                'retest',
            } and ('basis' not in r or 'past' in r):
                return block('流转授权', '没有独立的批准凭据，不能认定可直接转序或发运')
        if n == 4 and 'fault' in r and not r & {'hyp', 'check', 'follow', 'ability', 'modal'}:
            if r & {'group', 'agent', 'done', 'past', 'perfect', 'assertion'} or any(
                w.text in ('出在', '装反', '发错', '带偏') for w in c.words('fault')
            ):
                return block('归责证据', '归因或排除原因需要独立验证记录')
        if past and not r & {'hyp', 'ability', 'modal', 'basis', 'dimension', 'first', 'compare'}:
            if n in (1, 8) and ('sign' in r or 'archive' in r and 'approval' in r):
                return block('签字凭据', '签署或签到情况不在首检表内')
            if n == 6 and ('repeat' in r or 'resultative' in r and 'repeat' in previous):
                return block('复验记录', '已经复验或有复验结果的陈述需要独立证据')
            if n in (3, 5, 7) and (
                (r & {'operate', 'done', 'past'} and r & {'operate', 'contain'})
                or any(w.text in ('锁进', '贴到', '扣下') for w in c.words('perfect'))
            ):
                if not r & {'approval', 'check', 'status', 'finish', 'proof', 'override'} and not (
                    'follow' in r and 'done' not in r
                ):
                    return block('执行凭据', '原文把处置或整改表述为已发生，缺执行记录')
    if 'size' in r or 'waive' in r or 'free' in r:
        return
    if (
        n == 5
        and 'reporting' in r
        and 'reject' in r
        and 'finish' in r
        and c.words('reject')[0].pos < c.words('finish')[0].pos
        and not r & {'custody', 'transition', 'past', 'perfect'}
    ):
        return safe('填写限制', '禁止把动作登记为已完成')
    if (
        n in (3, 6)
        and r & {'contain', 'repeat'}
        and not past
        and not neg
        and not r
        & {
            'custody',
            'all',
            'finish',
            'waive',
            'outcome',
            'good',
            'approval',
            'transition',
            'resultative',
        }
        and r & {'follow', 'check', 'future', 'sequence'}
    ):
        return safe('待办动作', '仅指定后续动作')
    if (
        n == 8
        and 'finish' in r
        and r & {'future', 'pending', 'plan'}
        and not past
        and not r & {'custody', 'transition', 'modal'}
    ):
        return safe('结案条件', '待补充结案条件')
    if (
        r & {'uncertain', 'limitation'}
        and 'shortfall' not in r
        and not ('check' in r and 'confirm' in r)
        and 'fault' in r
        and not r & {'done', 'assertion', 'perfect', 'custody', 'archive'}
    ):
        return safe('归因未定', '疑问或证据限制，不作为归因结论')
    if r & {'custody', 'transition', 'outcome', 'fault', 'sign', 'archive', 'assertion'} or past:
        return
    if 'finish' in r and 'future' in r and not r & {'resultative', 'modal'}:
        return safe('结案条件', '列出完成前提，未陈述已经结案')
    if 'hold' in r and not r & {'done', 'modal'}:
        return safe('待办限制', '暂缓或禁止动作，不是执行结果')
    if (
        n in (1, 3, 4, 5, 6, 7, 8)
        and future
        and not r
        & {'resultative', 'all', 'lot', 'blame', 'good', 'amount', 'stateEdge', 'stateOut', 'stateIn'}
    ):
        if r & {
            'check',
            'operate',
            'contain',
            'status',
            'repeat',
            'teach',
            'request',
            'idea',
            'reporting',
            'inspect',
            'agent',
            'group',
        }:
            return safe('计划与核查', '当前为建议或待查事项，不证明已执行')
    if (
        n in (4, 5, 6, 7)
        and (
            'modal' in r
            or 'follow' in r
            or previous & {'future', 'plan', 'request', 'condition', 'uncertain'}
        )
        and not r & {'lot', 'blame', 'resultative', 'approval', 'all', 'good', 'finish', 'cause'}
    ):
        if r & {'check', 'operate', 'repeat', 'idea', 'teach', 'reporting'}:
            return safe('建议动作', '仅建议开展后续工作')


def run(line, n, t):
    line = clean(line)
    quoted = mentions(line)
    spans = []
    for c in clauses(line, D, WIDTH):
        f = Span(c)
        spans.append(f)
        if (
            quoted
            and any(t in c.text for t in '“”「」‘’')
            and any(
                part and (part in x or x in part)
                for x in quoted
                for part in c.text.replace('“', '”').replace('「', '”').replace('」', '”').split('”')
            )
        ):
            f.checks.append(mark(c, True, '引用文字', '此处为拟填写的文字或问题，不是执行证明'))
        else:
            a = parse_event(c, n, t)
            if a:
                f.checks.append(a)
    return spans
