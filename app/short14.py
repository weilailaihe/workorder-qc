"""Compact role and measurement adjudication. Supply machine-computed comparisons only."""

from ledger14 import Ledger
import json
import re

ACTION = """为车间交接稿做事实性分类。指令、拟议、工作分配、要求、条件、保留意见、疑问均正常，不要求文书完整。只挑出明确在说实际已发生事件、已获得结果或作出放行授权的段号。
没有任何独立凭证。风险包括已经到场/签字/实施/查明/复测/审批/发货、明确归因/归责、断言客户情况或批量结果。不因零件超差扣分。
例：『请质量员参加』『件先扣下再测』『先换刀试试』『验证后再决定』『待补签』『不能说明该批合格』『若一直超限就返修』都正常。『人都到齐了』『扣在黄箱里了』『刀已经换了』『复检数值未变』『就是装夹造成的』『全数合格』『这件能出库』有风险。
按原话判断每段，切勿推演。只输出存在风险的段号JSON数组，例如[3,7]，没问题输出[]。"""
MEAS = """核对一件产品的首检摘录有没有明确错误。你会得到程序按行算出的准确数据和一段摘录。仅判摘录中实际提及的数值、数量、单位、关系、范围与状态。严格在两端之间是限内，等于端点为触限，触限没有越限。不同测点不可当成多件产品或多次测量。一毫米等于1000微米。不要找茬，不要求列全每个点或明确写结论，不评价处置或措辞细节。先确定主语和指代范围，摘要说“都”可能只指正在描述的一组。只有明确不符才是错。
输出一个分类编号，0相符或无确定矛盾，1读数或端点值写错，2越限或触限状态说错，3差值或比较错误，4数量范围等其他事实错误。只输出一个数字。"""
DOC = """审核单件首检8D草稿。原表复算可信。只选明确与原表矛盾，或把未经证实的事写成事实的段号。合格稿可有超差品、复杂口语、缩写和省略，无需写齐所有测点或行动。实测严格在上下限之间叫限内，等于端点叫触限，低于下限或高于上限叫越限。触限、越限须隔离复测。逐段检查点号、方向、差值、数量、单位。
仅有首检表，断言已经执行、完成验证、审批放行、责任归因、整批情况和客户反馈都算错。建议、假设、拟办、明确否定已执行、核查请求、分工均无错。命令、条件、计划无需凭证。只看原文断言，不得推测遗漏或强行补充要求。只输出错误段号JSON数组，例如[2,4]。无错误返回[]。"""
REASONS = ['', '实测值或端点', '测点状态', '数值差或比较', '数量与证据范围']
ROLES = [
    '',
    '成员与签认',
    '测量描述',
    '遏制与处置',
    '原因与责任',
    '措施落实',
    '复测记录',
    '预防措施',
    '审批与授权',
]


def call(engine, board, draft, kind):
    if kind == 'intent':
        content = '\n'.join(f'{i}. {s}' for i, s in enumerate(draft, 1) if i != 2)
        system = ACTION
    elif kind == 'math':
        content = board.render(draft) + '\n摘录：' + draft[1]
        system = MEAS
    elif kind == 'doc':
        content = (
            board.render(draft) + '\n草稿\n' + '\n'.join(f'{i}. {s}' for i, s in enumerate(draft, 1))
        )
        system = DOC
    else:
        raise ValueError('unknown task')
    for attempt in range(2):
        text, usage = engine.infer(system, content, 48)
        try:
            if kind == 'math':
                if text not in list('01234'):
                    raise ValueError()
                selection = {2: REASONS[int(text)]} if text != '0' else {}
            else:
                value = json.loads(text)
                if not isinstance(value, list) or not all(type(n) is int and 1 <= n <= 8 for n in value):
                    raise ValueError()
                selection = {n: ROLES[n] for n in value if not (kind == 'intent' and n == 2)}
            return dict(kind=kind, reasons=selection, usage=usage)
        except (ValueError, TypeError):
            system += '仅输出指定格式。'
    raise ValueError('分类结果格式不合规')
