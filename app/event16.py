"""Resolve action status only when each event has an unambiguous scope.
A single affirmative fact requires its own evidence. A future tense in a
second clause cannot erase one. The in-process text score is advisory only.
"""
from equations16 import Input,Check,Miss,demand
from cues16 import likelihood
from language12 import clean
import re

NOW='眼下 现在 当前 目前 暂时 现阶段 这会儿 当下'
FUTURE='回头 下一步 随后 以后 接下来 明天 稍后 后续 待会 晚点'
CONDITION='要是 如果 假使 假如 若 如若 万一 倘若'
PREVENT='不要 不得 不准 不许 不能 先别 禁止 别 不可以 不允许 不应 暂缓'
AFFIRM='已经 刚刚 已 早就 均已 现已 都已 刚才'
OBLIG='须 要 得 必须 需要 需 还需 应当 应 还得 打算 安排 记得 计划 请 建议 准备 拟 考虑'
SUBJECT='本单 工单 这单 该单 异常单 质量单 单子 这张单 本批 本次 流程 本工单'
CLOSE='关闭 结案 结单 关单 关掉 审批 放行 批准 销项 销案 核销 签收 签署 签发 签掉 签字 通过 发货 归档 出库'
ATTACH='记录 附件 单据 凭据 复检单 复测单 证据 报告 材料 签到表 签到页 审批单 维修单 批复'
TOOLS='工装 夹具 卡具 设备 螺栓 定位销 刀具 检具 量具 机台 刀头 传感器 限位器 定位块 工件 工位'
WORK='校准 调整 更换 换刀 返修 整改 维修 排查 锁紧 紧固 清理 清洗 安装 调校 修复 返工 校验 修理 检查 试装 处置 处理'
ASSUMPTION='磨损 松 脱落 失准 松动 跑偏 卡死 偏斜 破损 偏摆 变形 错位 装反 漏装'
HYP='原因 问题 异常 故障 偏差 偏摆 毛刺 振动 温度 人为 误差 刀偏 主轴 装夹不当'
TRAIN='培训 交底 宣贯 讲解 宣讲 强调 通报 说明 讲 讲到 通知'
GROUP='例会 早会 晨会 班前会 交接会 夜班 班组 班后会 早班 培训会 组会'
GOAL='该项 此项 这一项 这个问题 这点 这件事 事项 这件事情 异常 相关要求 这条'
DATA='复检 复验 复量 重测 复测 重做 再量 复查'
FIND='核查 检查 确认 确定 查到 查明 观察到 发现 证明 验证'

def future(q):
    return q.pop(FUTURE) or q.pop(NOW)

def predicate(q,words):
    q.pop('这边 那边 这里')
    past=q.pop(AFFIRM)
    order=q.pop(PREVENT+' '+OBLIG+' 再 随后')
    demand(not (past and order))
    q.pop('先 再 重新 再次 进行 一并')
    act=q.must(words)
    tail=q.pop('完毕 完成 好了 完了 过了 过 完 好 了')
    demand(not (tail and order))
    demand(order or past or tail)
    return 'fact' if past or tail else 'plan',act

def clause(s,n,part,condition):
    q=Input(s)
    later=future(q)
    def take(label,action):
        q.end()
        return label,action
    if n==8:
        if q.pop('等 待 等到 待到'):
            q.must(ATTACH);q.must('到 到了 到齐 齐了 齐全 交齐 补齐 签回 齐备 回来')
            q.pop('后 之后 以后')
            if not q.s:return take('if','前提待满足')
            q.must('再 才 再行 方可 才能');q.pop('谈 考虑 进行 办理 申请 讨论')
            return take('plan',q.must(CLOSE))
        q.pop(SUBJECT)
        if q.pop(ATTACH):
            q.pop('后边 后面 之后 后续 稍后 回头')
            q.must(OBLIG+' 再');q.must('补 补上 补齐 补交 提交 提供 留存')
            return take('plan','待补凭据')
        return take(*predicate(q,CLOSE))
    if n==4:
        if q.pop(TOOLS+' '+HYP):
            q.pop(ASSUMPTION)
            q.pop('所 引起的')
            q.must('造成 造成的 导致 导致的 引发的 引起 引起的 造成了')
            q.must('?')
            return take('question','原因疑问')
        q.pop('这个 这 这事 仍 还')
        q.must(OBLIG);q.pop('拿 查 对照 用 根据 结合')
        q.pop(ATTACH+' 原表 数据 结果')
        q.pop('来 再 进一步')
        q.must(FIND+' 核 对照 比对 核实 核对')
        return take('plan','待核原因')
    if n==7:
        if q.pop(GROUP):
            q.pop('上 里 时 中 期间')
            label,verb=predicate(q,TRAIN)
            q.pop(GOAL)
            return take(label,verb)
        q.must(OBLIG)
        q.pop('要 需 再')
        q.must('留 留下 留存 存好 保存 保管 整理 补 补全 补齐 归档 上交 提供')
        q.must('签到 签字 '+ATTACH)
        return take('plan','留存记录')
    if n==5:
        if q.pop(CONDITION):
            q.pop('确实 真的 真')
            q.pop(FIND)
            q.must(TOOLS)
            q.must(ASSUMPTION)
            q.pop('了 的话')
            return take('if','假设故障')
        if condition:q.pop('才 则 就 方')
        q.pop(TOOLS+' 现场')
        result,verb=predicate(q,WORK)
        q.pop(TOOLS+' 其他因素 其余原因 其余项目 其它因素 剩下的 其他工位 其他问题')
        return take(result,verb)
    if n==6:
        if q.pop('都 均 全部'):
            q.must('比 相比于 较');q.must('先前 原先 之前 上次 首检 原来 以前')
            q.pop('更 更加 还要 要')
            q.must('稳定 准确 平稳 好 正常 均匀 集中 可靠')
            return take('fact','复验比较结论')
        q.pop('还 仍 依然')
        if q.pop('没 没有 未 尚未 暂无'):
            q.pop('收到 拿到 见到 等到')
            q.must('回单 回执 结果 复测结果 '+ATTACH)
            return take('plan','未见回单')
        q.must(DATA)
        q.pop('的')
        q.must('读数 数 数值 数据 结果 值 测值 记录')
        mode=q.must(PREVENT+' 没 未 没有')
        q.must('往 在 到 进');q.must('首检栏 首检表 原表 首检记录 原始表 原始记录 初检栏 初检表')
        q.pop('里 中 上')
        q.must('登记 填 填写 抄 写 记 填入 写入')
        return take('background' if mode in ('没','未','没有') else 'plan','复验记录与原表分开')
    raise Miss()

def resolve(text,n):
    cs=[v for v in re.split(r'[,;。\n]+|(?<=\?)',clean(text)) if v]
    if not 1<=len(cs)<=4:return
    steps=[];governed=False
    try:
        for j,c in enumerate(cs):
            mode,verb=clause(c,n,j,governed)
            demand(mode!='if' or j+1<len(cs))
            if governed:demand(mode=='plan')
            governed=mode=='if'
            steps.append((mode,verb))
        asserted=[v for mode,v in steps if mode=='fact']
        if asserted:
            return Check(False,'首检表无法证明「'+'、'.join(asserted)+'」已发生，需单独的过程记录或签认。')
        demand(all(mode!='background' for mode,v in steps))
        return Check(True,'仅含条件、待办、否定或疑问，未声称已完成。涉及'+'、'.join(v for mode,v in steps))
    except Miss:return

def assist(text,n):
    if n not in (1,3,4,5,6,7,8):return
    # This signal affects the order of manual questions only.
    vals=[likelihood(x,n) for x in re.split('[，。；,;？！?!\\n]',text) if x]
    if not vals or None in vals:return
    return max(vals)
