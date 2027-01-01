"""Scope-aware polarity for assertions, questions, prerequisites and missing proof.
A complete negative statement about missing evidence cannot certify release.
Only a closed clause can be used to discharge an earlier semantic doubt.
"""
from equations16 import Input,Miss,Check,demand
from event16 import DATA,ATTACH,NOW,TOOLS,WORK,TRAIN,CLOSE
ABSENT='尚未 暂未 还未 没有 无 暂无 尚无 没 还没有 还没 未见 找不到 暂时没有 没见到 未 曾未'
PAPER=ATTACH+' 证明 凭证 结果 结论 签字 回执 照片 原始记录 检测记录 记录单 单据 记录表 报告单 签名 数据 处置单 方案 证书 图像'
ACTION=WORK+' '+DATA+' '+TRAIN+' '+CLOSE+' 保养 排除 补测 复验 更换 签认 验收 审核 修改 调节 变更 校核 更改 执行 处置 实施'
DUTY='请 仍需 可考虑 先 还需 需要 应当 建议 要 须 需 还得 得 应 必须 计划 待'
BEFORE='前 之前 以前 之后 之后再 后 后再 后才 以后 以后再 时 方可 才能'
UNCERTAIN='可能 据说 疑似 再确认 确认是否 尚待 哪怕 问题 暂不 不会 我看 不知道 据称 倘若 万一 也许'
ANCHOR='事情 原因 根因 问题 起因 成因 诱因 故障原因 具体原因 异常原因 真正原因'
ISSUE='异常 松动 磨损 偏差 松 破损 变形 松脱 损坏'
MACH=TOOLS+' 定位块 垫片 支承块 压板 挡块 刀片 卡爪 衬套 虎钳 工具 主轴 模具 夹头 压力表 工艺参数'
VALUE='合格 达标 通过 验收 完工 完成 签收 签字 审批 核准 放行 交接'
def denial(c):
    q=Input(c)
    q.pop('到目前为止 至今 截止目前 当前为止 '+NOW)
    q.pop('也 还 仍 仍然 并 其实')
    q.pop('尚 暂 还')
    if q.pop(ABSENT):
        q.pop('取得 收到 提交 形成 任何 出具 附 提供 补交')
        q.pop(DATA+' 首检后 量具 变更 整改 培训 审批')
        q.pop('的');q.must(PAPER);q.end()
        return '未提供独立凭证'
    if q.s.startswith('m'):
        import re
        point=re.match('m0?[1-8](?=复|重|补)',q.s)
        demand(point);q.s=q.s[point.end():]
    x=q.pop(DATA+' '+PAPER+' '+ANCHOR)
    demand(x)
    q.pop('结果 记录 意见 结论 信息 单据 报告')
    q.pop('也 还 仍 仍然')
    q.pop(NOW)
    q.must('未定 不清楚 未知 未明 不明 未确认 待确认 待查 未查明 未查清 未出 未形成 尚未形成 还没出来 尚未提交 待补 未提供 缺失 尚缺 待查明 暂无 暂缺 待定 未安排 尚未安排 未做 尚未做 未实施 未开展 未执行')
    q.end();return '声明尚待核实'

def process(q):
    q.pop('本次 该项 此项 后续')
    q.pop('先 再 重新 一并 继续 进行 启动')
    q.pop('工具 工装 '+MACH)
    return q.must(ACTION)

def condition_line(c):
    q=Input(c)
    if q.pop('等 待 等到 待到'):
        if q.pop(ROLES+' 主管'):
            q.must('确认 复核 签名 审核 签字');q.end()
            return '待确认'
        q.pop('先 完成')
        process(q);q.pop('完成 到位 确认 通过')
        q.must('后 之后 以后')
        if q.s:
            q.pop('再 需要 需 将 再行')
            q.pop('对首件 对本件 对该件 对此件')
            process(q)
        q.end();return '前置条件'
    raise Miss()

def plan(c):
    q=Input(c)
    q.pop(NOW);q.pop('也 仍')
    if q.pop('未 尚未 还未 没有 还没有 没 还没'):
        word=q.pop('安排 完成 实施')
        demand(word or q.s)
        if q.s:process(q)
        q.end();return '声明未执行'
    q.pop('再 先')
    q.must('决定是否 讨论是否 计划是否 确认是否 要不要 是否')
    process(q)
    q.pop('压力 保压压力 尺寸 工装 参数 方案 温度 转速 速度 刀补 频率 进给量 '+MACH)
    q.end();return '是否执行尚待确认'

def semantic(pts,n,parts):
    demand(n in (4,5,6,7,8) and 1<=len(parts)<=5)
    modes=[]
    for c in parts:
        for fn in (denial,condition_line,plan):
            try:
                modes.append(fn(c));break
            except Miss:pass
        else:raise Miss()
    demand(modes!=['前置条件'] or len(parts)==1 and '后' in parts[0] and not parts[0].endswith('后'))
    return Check(True,'；'.join(dict.fromkeys(modes))+'。没有认定已执行或已获得批准。')

def group(pts,n,parts):
    demand(n in (3,4,6))
    status=[]
    for clause in parts:
        q=Input(clause)
        q.pop('首检表内 首检表中 表中 原表中 表内 该单 本次 首检 本表 全表')
        q.pop('均 都 全部')
        if q.pop('无 没有 未见 不存在'):
            kind=q.must('触限 越限 越界 压线 超差 触边 触及限值')
            q.pop('的 点 项 点位 测点')
            q.end()
            edge=kind in ('触限','触边','压线','触及限值')
            count=sum((p.x in (p.high,p.low)) if edge else (p.x>p.high or p.x<p.low) for p in pts)
            status.append((count==0,kind+' '+str(count)+' 项'))
        elif q.pop('无需 不用 无须 不必 不需要 暂免 免于'):
            q.pop('安排 进行 实施')
            q.pop('隔离');q.pop('并 和 及');q.must(DATA);q.end()
            rows=[p.key for p in pts if not p.low<p.x<p.high]
            status.append((not rows,'触限或越限须复核 '+('、'.join(rows)or '0 项')))
        else:raise Miss()
    demand(status)
    return Check(all(ok for ok,_ in status),'；'.join(s for _,s in status),tuple(pts))

def evaluate(pts,n,parts):
    if not parts:return
    for fn in (semantic,group,routine):
        try:return fn(pts,n,parts)
        except Miss:pass

def explicit(c):
    """Positive scope. Never infer a completed action from a bare past noun."""
    if any(w in c for w in (UNCERTAIN+' '+BEFORE+' 无 还没 未 没 不 无 别 等 待 核对 应该 请求 请 需 才算 想 准备 并非 应 当心 检查是否 不能 让 核实 之前 作为').split()):return False
    if any(v in c for v in '可以断定 能断定 确定为 已定性为 断定是 判明 判定根因 根因确定 根因就是 证实系 确认为'.split()) and any(w in c for w in (ANCHOR+' '+ISSUE+' 所致 引起 导致 造成').split()):return True
    if any(v in c for v in '是事实 属实 已完成 已落实 已办妥 完毕 完成了 好了 过了 妥了'.split()) and any(w in c for w in (ACTION+' 改过 修过 调过 换过 换好 调好 换完 修好 校完 装好 改好 签好 核完').split()):return True
    if c.endswith(('齐全','齐了','齐备','齐备了','齐全了','齐套','齐套了')) and any(w in c for w in PAPER.split()):return True
    if c.endswith(('了','过','完成','办妥','完毕')) and any(w in c for w in ('存放 装完 返修 复盘 执行 复核 复测 补测 回签 启用 出货 签过到 签到 复验 封存 发运 入库 落实 提交 转序 转运 签批 送检 确认实施 复检').split()):return True
    if '确实' in c and c.endswith(('过','过了','了')) and any(t in c for t in MACH.split()):return True
    return False

ROLES='质量主管 质检员 质量经理 班组长 计量员 复核员 质量员 现场检验 工艺员 工艺师 工艺工程师 值班技术员 检验班长 带班师傅 计量室 操作员 线长 班长 检验员 检验组 检验 生产 机加 装配 工艺 计量 质量 技术 工程 设备 制造 品质 车间 现场 设计 维修 生产班组 工艺组 质量组 生产组'
def routine(pts,n,parts):
    demand(n in (1,4,5,6,7,8) and len(parts)<=4)
    seen=[]
    for c in parts:
        q=Input(c)
        if n==1:
            q.pop('暂定 先由 拟由 拟请 请 由 建议由 需要')
            q.must(ROLES)
            while q.pop('与 和 、 同 及'):
                q.must(ROLES)
            q.pop('将 将要 计划 拟 准备')
            q.pop('一起 一同 共同 协同 主要 联合 来 先 暂时')
            q.must('牵头 主导 协助 配合 参加复核 把关 跟进 负责 复核 参与 协调 汇总 协办 负责复核 负责确认')
            seen.append('只涉及人员分工')
        elif n==4:
            q.pop('请 建议 考虑 需要 需 拟')
            q.must('先排查 先查 先确认 先核查 先排除 先核实 排查 需排查 检查 查一下 查看 评估 排除')
            q.pop('一下 是否 有无')
            q.must(MACH)
            q.must(ISSUE+' 装偏 误差 偏置 松脱 装反 跳动')
            q.pop('的可能 的可能性 的影响')
            seen.append('拟排查原因')
        elif n==5:
            q.pop('对 将 给')
            if q.pop(MACH):
                q.pop('进行 加以');q.pop('重新 再次')
                q.must(WORK+' 标定')
                demand(len(parts)>1)
                seen.append('要求调整')
            else:
                q.must('计划 拟 预计 打算 准备')
                q.pop('明天 明日 上午 下午 今天 今晚 下班前 下周 近期 近期内 后续 明早 稍后')
                q.must('完成 实施 执行 开始 开展')
                seen.append('未来安排')
            demand('未来安排' in seen or c!=parts[-1])
        elif n==7:
            q.must('考虑 需 需要 计划 先 请 应当 建议 打算 拟 要 须 必须')
            q.pop('给 向 面向 对 在 组织')
            q.pop('下一班 下个班 下班 次日 明天 下一批 接班人 现场人员 全员 班组 全组 早班 夜班 工人 岗前 班前会 早会 例会')
            q.pop('安排 开展 进行 再 做 一并 组织')
            q.must(TRAIN+' 宣导')
            seen.append('计划宣导')
        elif n==6:
            if q.pop('请等 要等 等待 仍需等 等'):
                q.pop('明早 明天 明日 下午 今晚 早班 明天上午')
                q.pop('再 出 提交 补交 发来 提供')
                q.must(DATA)
                q.must('单 结果 报告 数据 结论')
                q.end()
                seen.append('等待复验材料')
                continue
            q.must(DATA)
            q.pop('单 '+PAPER)
            q.pop('还 暂时 仍 先 还得 仍需 需要 需 要 得')
            q.must('等 再等 等待 待定 尚待确认 待确认 待出 待反馈 待提交 待提供')
            seen.append('复验尚未给出结果')
        else:
            requirement=DATA+' 审批 签字 复核 确认 批准 核准 复审 签批 验收 主管核准'
            q.must(requirement)
            while q.pop('及 与 同 和 、 并 并经'):
                q.must(requirement)
            q.pop('完成 通过 齐备')
            q.must('前 之前 以前')
            q.must('不得 不 不能 不许 不予 暂不 不准 请勿 先不 不要 禁止')
            q.must(CLOSE+' 转序 出货')
            seen.append('前置条件满足前禁止关闭或放行')
        q.end()
    demand(seen and (n!=5 or '未来安排' in seen))
    return Check(True,'；'.join(dict.fromkeys(seen))+'，仍需主管核实。')
