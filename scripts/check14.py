"""Offline product controls: quantity invariants, conflicting reviews, missing engines, manifests."""

from pathlib import Path
import sys, random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
import review13, review14
from ledger14 import Ledger, Point, mm, risks
from audit14 import assess, advise
from decimal import Decimal


class Stub:
    def start(self):
        pass

    def infer(self, *args):
        return '{}', {'prompt_tokens': 0, 'completion_tokens': 0}


def run():
    rng = random.Random(121415)
    status = ['越下限', '触下限', '严格限内', '触上限', '越上限']
    total = 0
    for k in range(50):
        a = rng.randrange(2, 500000)
        b = a + rng.randrange(2, 99)
        values = [a - 1, a, a + 1, b, b + 1]
        order = list(range(5))
        rng.shuffle(order)
        table = [[mm(a), mm(b), mm(values[i])] for i in order]
        board = Ledger(table)
        for j, i in enumerate(order):
            p = board.points[j]
            assert p.state == status[i] and p.center * 2 == a + b
            for direction in (-1, 0, 1):
                draft = ['待核实。'] * 8
                draft[1] = f'公差{mm(a)}~{mm(b)}：M{j+1:02}实测{mm(values[i]+direction)}毫米。'
                hard = risks(board, draft)
                assert bool(hard) == bool(direction), (table, draft)
                if hard:
                    assert hard[0]['point'] == p.key
                total += 1
        assert '触限2处' in board.render(draft) and '越限2处' in board.render(draft)
    print('PASS direct read mutations incl. reordered point indices', total)
    rows = [['34.000', '34.051', '34.000'], ['6.010', '6.017', '6.014']]
    draft = [
        '请班组跟进。',
        'M01实测34.001毫米。',
        '原件暂时留在原处。',
        '先核查。',
        '待完善。',
        '待核。',
        '留空。',
        '待签字。',
    ]
    board = Ledger(rows)
    assert board.points[0].center == Decimal('34025.5')
    assert '3.4厘米' in board.render(['改写成厘米'])
    baseline = review13.analyze(rows, draft)
    votes = {'report': {}, 'acts': {}, 'numeric': {}}
    record = assess(board, draft, baseline)
    z = advise(record, draft, votes, {})
    assert 2 in z['local'] and z['needsHuman']
    pending = advise(record, draft, {}, {}, True)
    assert sorted(set(pending['local'] + pending['manual'])) == list(range(1, 9))
    draft[0] = '未查证的说法。'
    z = advise(record, draft, dict(votes, report={1: '缺到岗凭证'}), {})
    assert 1 in z['manual'] and z['needsHuman']
    assert z['local'] == record['local']
    for msg in ['M01实测34.001毫米。', 'M01实测34.000毫米。']:
        draft[1] = msg
        base = review14.deterministic(rows, draft)[1]
        model = advise(base, draft, {'math': {2: '测量描述'}}, {})
        assert model['local'] == base['local']
    print('PASS fail closed, unit conversion, abstention, advisory cannot change risk')
    from predict14 import guard

    guard('socket.connect', (None, ('127.0.0.1', 1234)))
    for address in ['192.0.2.1', '0.0.0.0', 'example.com']:
        try:
            guard('socket.connect', (None, (address, 443)))
        except RuntimeError:
            pass
        else:
            raise AssertionError(address)
    print('PASS restricted to loopback')


if __name__ == '__main__':
    run()
