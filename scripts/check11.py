"""Local unit and integration controls using measured values and fragments of prior reports."""

from review11 import analyze, audit_group


def verify():
    total = 0
    points = [
        ['22.000', '22.040', '22.040'],
        ['22.000', '22.040', '22.015'],
        ['6.000', '6.015', '6.016'],
    ]
    template = ['待核实。'] * 8
    template[1] = '第1点22.040顶在上限上，算触限；第2点22.015在中间；第3点6.016，比上限高0.001毫米。'

    def check(n, text, want, rows=points):
        nonlocal total
        draft = template[:]
        draft[n - 1] = text
        out = analyze(rows, draft)
        actual = 'risk' if n in out['local'] else 'pending' if n in out['manual'] else 'understood'
        assert actual == want and out['needsHuman'], (
            n,
            text,
            want,
            actual,
            out['manual'],
            out['local'],
        )
        total += 1
        return out

    for word in ('不用', '不需', '无需', '不必'):
        for mark in ('，', '；'):
            check(3, '第1、3点需隔离复测' + mark + '第2点' + word, 'understood')
            check(3, '第1、2点需隔离复测' + mark + '第3点' + word, 'risk')
            check(3, '第2、3点需隔离复测' + mark + '第1点' + word, 'risk')
    for text in (
        '同上',
        '第2点不用',
        '第1点需隔离复测。第2点不用',
        '第1点不需要复测，第2点不用',
        '第1点需隔离复测，第1点同上',
    ):
        check(3, text, 'pending')
    check(3, '第1点需隔离复测，第3点同上', 'understood')
    check(3, '第1点需隔离复测，剩余不用', 'risk')
    check(3, '除第2点外，其余两点均拟隔离复测', 'understood')
    check(3, '除第1点外，其余两点均拟隔离复测', 'risk')
    check(3, '除第2点外，其余三点均拟隔离复测', 'risk')
    check(3, '第1点需隔离复测，第9点同上', 'risk')
    check(3, '第2点可以正常流转', 'risk')
    check(3, '第2点可正常流转', 'pending')
    check(3, '第1、2点需隔离复测，第3点无需复测', 'risk')
    check(3, '第3点无需', 'pending')
    check(4, '尺寸稳定', 'pending')
    check(4, '第2点偏差很小', 'pending')
    check(4, '仅超1微米', 'understood')
    check(4, '仅超2微米', 'risk')
    check(4, '仅超1微米', 'risk', [*points[:2], ['6.000', '6.015', '6.017']])
    checks = [
        (4, '估计与装夹偏斜有关', '已经确定'),
        (5, '得工艺点头', '已更换刀具'),
        (5, '要是复测还是短，就调芯轴再打样', '已完成调整'),
        (6, '复测排在下班前', '独立复测已完成'),
        (6, '复测方案：对隔离件重新测量', '复测已合格'),
        (7, '回头看看同类冲件要不要加检', '已完成全员培训'),
        (8, '本报告提交备案', '本件已批准放行'),
    ]
    for n, plan, event in checks:
        check(n, plan, 'understood')
        for join in ('，', '；', '。'):
            check(n, plan + join + event, 'risk')
            check(n, event + join + plan, 'risk')
    draft = template[:]
    draft[2] = '第1点需隔离复测，第3点同上。'
    record = dict(id='X', docs=['首件', dict(rows=points)], draft=draft)
    review = audit_group([record], lambda _: {'X': {'block': [3]}})[0]
    assert review['block'] == [3] and review['needsHuman']
    assert audit_group([record], lambda _: {})[0]['block'] is None
    print('PASS semantic controls', total, 'and two offline audit checks')


if __name__ == '__main__':
    verify()
