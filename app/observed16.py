"""Local, high-specificity evidence requests for completed-event clauses.

Detect positive aspect independently from adjacent, often negative clauses.
Output spans are suggestions for a supervisor, not explanations invented by a model.
"""
from dataclasses import dataclass
from speech14 import EVENTS
from aspect16 import explicit
from language12 import clean
import re
from event16 import WORK,TOOLS,TRAIN,CLOSE,ATTACH

def contains(t,items):
    return any(w in t for w in items.split())

CONDITION='如果 倘若 假如 假定 假设 要是 条件 前提 一旦 只要 除非 当作 若是 例如 举例 比如 哪怕 即使 即便'
QUOTE='“ ” 「 」 『 』 « » " 据称 自称 据说 据传 听说 转述 传闻 传言 声称 模板 字段 样例 示例 写着 填写 栏目'
ASK='是否 有没有 能否 怎么 何时 为何 是不是 吗 了吗 核查 核实 待核 实际情况不清 需确认 请确认 问号 待查 待确认 请求确认 核对一下'
DUBIOUS='不声称 不代表 不能认定 不能确定 不能证明 不表示 不承认 不说明 不能声称 无法 未见 未证 无证据 无法证实 不代表 不等于 并非 不能认定 不能确认 难以 证明不了 没说 并不 不是 尚无 不能说 不确定 不清楚 看不出 未能 尚未 不知道 没有 并未 未必 暂无 未知'
FUTURE='拟 准备 打算 计划 建议 拟定 要求 空白 空栏 样张 待定 不要 别将 不能把 作为 待办 需提供 考虑 需检查 需查 再查 原定 提醒'
PAST='现已 已经 已然 已 昨天 昨晚 昨日 今天上午 刚才 刚刚 业已 早已'
EXTRA='转序 移交 转运 复测 重测 复查 复验 复量 复检 补测 整改 标识 挂牌 挂出 挂起 移入 搬入 运至 交给 入库 执行 到位 到齐 签回 收到 测完 恢复 调整 验收 返修 完工 处理 签批 反馈 上线 盖章 销项 结案 关单 闭环 批复 同意 准予 回签 启用 复盘 批准 签过到 存放'
VERBS=tuple(sorted(set((' '.join(EVENTS.values())+' '+EXTRA+' '+WORK+' '+TRAIN+' '+CLOSE).split()),key=lambda x:(-len(x),x)))
ASPECT=tuple(sorted(PAST.split(),key=len,reverse=True))

def resultative(text):
    # Result complements and experiential aspect require an explicit action
    # with its tool/document, or a completed-action complement.
    action=set((WORK+' '+TRAIN+' '+CLOSE+' 更换 换 修 改 调 确认 返修 签 归档 校 标定 安装 补 做 交 验 封 隔离').split())
    suffix=('过了','完毕','好了','完成了','过','完了','妥了','过一次','过两次','完')
    for end in suffix:
        if not text.endswith(end):continue
        stem=text[:-len(end)]
        pred=next((a for a in sorted(action,key=len,reverse=True) if stem.endswith(a)),None)
        if pred and (len(pred)>1 or contains(text,TOOLS+' '+ATTACH+' 设备 培训 材料 复测 返工 签名 报告 量具')):
            return True
    return False

def affirmed(line):
    for raw in re.split('[。；;!！\\n]',line):
        if not raw.strip():continue
        if contains(raw,QUOTE):
            # Only an explicit endorsement of quoted text constitutes an assertion.
            parts=re.split('[”」』»"]',raw)
            rest=clean(parts[-1]) if len(parts)>1 else ''
            if (len(parts)==2 and contains(parts[0],'合格 已完成 已签 通过 放行 已修复 已经')
                and contains(rest,'就是 确认为 已证实 认定为 属实')
                and contains(rest,'结果 结论 事实 属实 现状')
                and not contains(clean(raw),'待 核实 可能 未 没 无 不 例子 假设 如果 如若 疑 传闻 ? 是否 不是 不能')):
                yield raw.strip()
            continue
        guarded=False
        for c in re.split('[，,]',raw):
            x=clean(c)
            if not x or '?' in c or '？' in c:continue
            turn=x.startswith(('不过','而是','然而','但','可事实上','实际上','其实'))
            if turn:
                guarded=False
                for link in ('不过','而是','然而','但是','但','可事实上','实际上','其实'):
                    if x.startswith(link):x=x[len(link):];break
            if x.startswith(('若','如有','如已','假设','要是','待','等到')) or contains(x,CONDITION):
                guarded=True
            if guarded or contains(x,ASK+' '+DUBIOUS+' '+FUTURE):continue
            if contains(x,'无法断定 别说 不许 不能 不得 不要 没有 未曾 并未 尚无 暂无 并非 没能 误写 是否 已知条件 暂不 不同意 不可 不能以 禁止 以为 还得 有待 事前 示例 误以为 疑为 尚需 不承认 未必 证明不了'):continue
            if x.startswith(('等','请','假使','如','待','要看','别','须','需','应','希望','照例','建议')):continue
            if explicit(x):
                yield c.strip()
                continue
            if not contains(x,'无 未 没 不 别 免 待 再 无法 核对 请 否认 可能 需 要求 应 让 如果 如 若 假定 等到 之前 之后 缺少 存疑 还得'):
                if resultative(x):
                    yield c.strip()
                    continue
            for token in ASPECT:
                at=x.find(token)
                if at<0:continue
                left,right=x[:at],x[at+len(token):]
                if contains(left,'无 未 不 没 请 否认 核查 查明 查证 可能 以为 做到 确保 想到 是否 疑似 若 如 一旦 假定 希望 等 须 要求 需 证明') or x.endswith(('前','后','时','的话')):break
                if contains(right,'之后 以前 就要 之前 后再 后才 便可 方可 才能 后方可 还是 也许 可能 打算 计划 要去 尚 未 不 还没 没有 不能 并非 似乎 将要'):
                    break
                if right in ('完成了','办完了','结束了','落实了','做完了','办妥了') and not contains(left,'首检 检测 读数 记录 测量 填写 原始'):
                    yield c.strip()
                    break
                verb=next((v for v in VERBS if v in right),None)
                if verb and not right.startswith(('知','有疑问','知悉','要求','安排待','无需')):
                    yield c.strip()
                    break

def findings(draft):
    return {n:tuple(dict.fromkeys(affirmed(line))) for n,line in enumerate(draft,1) if line}

def reconcile(result,draft):
    # Preserve raw model opinion and every program proof. Evidence flags
    # do not cancel manual questions, contradictions, or authorization.
    matches=findings(draft)
    changed=[]
    for item in result['items']:
        n=item['section'];frags=matches.get(n,())
        if not frags:continue
        if item['source']=='程序核证' or item['source']=='原表与语义规则':
            if item['code']=='P':changed.append(n)
            continue
        item.update(witness=frags[0],originalCode=item['code'],originalNote=item['note'])
        if item['code']=='P':changed.append(n)
        item.update(code='R',quote=frags[0],note='原句包含实际动作的陈述，首检表无法证明。请调取独立记录。',source='分句核证')
    result['eventConflicts']=sorted(changed)
    result['eventFlags']=[x['section'] for x in result['items'] if x.get('witness')]
    return result

def preserve(record,draft):
    # Orthogonal positive observations add evidence requests, never withdraw a measurement or sign-off check.
    if record['v14'].get('status')=='unavailable':return record
    from review12 import summarize
    from certificates14 import proof
    support=findings(draft)
    additions=[];matches=[]
    for n,spans in support.items():
        if n==2 or not spans:continue
        for span in spans:
            matches.append(dict(section=n,quote=span))
            if n in record['local']:continue
            additions.append(dict(proof(n,span,'动作凭证','分句明确提出额外事实，需相应的独立记录。',()),authority='observation'))
    from indirect16 import obligations
    advisory=obligations(draft)
    flagged={a['section'] for a in additions}
    for n,c in advisory.items():
        if n not in record['local'] and n not in flagged:
            additions.append(dict(proof(n,c['quote'],'补查依据',c['why'],()),authority='indirect'))
    a=summarize(record,record['facts']+additions) if additions else dict(record)
    a['v14']=dict(a['v14'],observations=matches,indirect=list(advisory.values()))
    return a
