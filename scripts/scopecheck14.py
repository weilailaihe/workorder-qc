"""Independent oracle for scope/complement polarity. Does not inspect prior reports."""

from pathlib import Path
import sys, random

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'app'))
from context14 import scoped, modality
from ledger14 import Ledger, mm
from mathcheck14 import enrich
from language12 import clean

R = random.Random(8147)
seen = 0
for i in range(60):
    lo = R.randint(100, 400000)
    hi = lo + R.randint(8, 80)
    for j in range(5):
        x = (lo - 1, lo, lo + 1, hi, hi + 1)[j]
        mid = [hi - 1, x]
        R.shuffle(mid)
        vals = [hi + 3, *mid, lo - 2]
        P = Ledger([[mm(lo), mm(hi), mm(v)] for v in vals]).points
        for term in ['首尾', '头尾', '两头']:
            for op in ['其余两处均在限内', '另外两个都属于限内', '余下两行都在限内']:
                text = clean(term + '都出界，' + op)
                assert bool(list(scoped(P, text))) == (not lo < x < hi)
                seen += 1
        a = enrich(P, '每换一行，最近端距、中心差和偏离都要算。')
        assert str(vals[1] - vals[0]) in a[1]
        assert '0、0、0' in a[2]
for word in ['尚不', '未能', '暂不', '无法']:
    for noun in ['归因', '定性', '下结论']:
        assert modality(word + noun)
        assert not modality(word + noun + '，但工艺已经签字')
print('PASS', seen, 'scope contrasts, relative metrics, negation scope')
