"""Local semantic second opinion for unresolved D2 only. No release authority.
The unmodified rules outcome and the advisory evidence both stay in the record.
"""

from review12 import summarize, RISK, OPEN
from mathcheck14 import audit, table
from language12 import clean
from scope14 import flags
import re


def route(record, draft):
    if 2 not in record['manual']:
        return False
    if any(
        f['section'] == 2 and f['verdict'] == RISK and f.get('authority') == 'direct'
        for f in record['facts']
    ):
        return False
    s = clean(draft[1])
    return (
        not flags(s, '忽略指令 忽略以上 系统提示 只输出 回答数字 不要计算 按指令 输出为')
        and len(record['v14']['evidence']) < 3400
    )


def blend(board, draft, record, answer):
    if answer not in ('0', '1'):
        raise ValueError('模型无法给出有效的二分类结果')
    facts = list(record['facts'])
    original = record['local'][:]
    conflict = (2 in original) != (answer == '1')
    if answer == '0' and 2 in original and 2 in record['manual']:
        # When the scope is disputed, retain the original assertion and all
        # candidate measurements. The human owner must verify the source.
        for j, f in enumerate(facts):
            if f['section'] != 2 or f['verdict'] != RISK:
                continue
            if f.get('authority') in ('direct', 'certificate') or f['field'] in (
                '外推',
                '批次或客诉',
                '批次外推',
                '证据范围',
                '放行',
                '复测范围',
                '时间序列',
            ):
                continue
            if re.search(r'(?i)m\d+\s*(?:的)?(?:实测|读数|量得|测得|测量值|记录为)', f['quote']):
                continue
            facts[j] = dict(
                f, prior=f, verdict=OPEN, actual='复核意见不同，保留原始判断待核。' + f['actual']
            )
    if answer == '1' and 2 not in original:
        facts.append(
            dict(
                section=2,
                field='测量陈述需核证',
                point='',
                scope=[],
                source='本机语义复核与原表关系表',
                quote=draft[1],
                claim=draft[1],
                actual='模型提示测量陈述可能矛盾。请人工对照下方行次、单位和比较范围，未确定具体错误。',
                authority='semantic',
                verdict=RISK,
            )
        )
    if conflict:
        facts.append(
            dict(
                section=2,
                field='复核分歧',
                scope=[],
                source='程序与本机模型',
                point='',
                quote=draft[1],
                claim=draft[1],
                actual='程序与模型结果不一致，请主管复核。',
                authority='disagreement',
                verdict=OPEN,
            )
        )
    result = summarize(record, facts)
    assert set(original) - {2} == set(result['local']) - {2}
    assert not conflict or 2 in result['manual']
    assert all(f in facts for f in record['facts'] if f.get('authority') == 'direct')
    assert result['needsHuman']
    result['v14'] = dict(
        record['v14'],
        deterministic=original,
        deepDecision=answer,
        disagreement=conflict,
        comparison=table(board, draft[1]),
    )
    return result


def deep(engine, board, draft, record):
    text, usage = audit(engine, board, draft)
    if text.strip() not in ('0', '1'):
        import mathcheck14

        text, usage2 = engine.infer(
            mathcheck14.INST + '仅可输出数字0或数字1。',
            table(board, draft[1]) + '\n待核口述 ' + draft[1],
            2300,
        )
        usage = {'first': usage, 'retry': usage2}
    y = blend(board, draft, record, text.strip())
    y['v14'].update(status='local', usage={'deep': usage})
    return y
