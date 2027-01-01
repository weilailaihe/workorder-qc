"""Apply only the clause layer to sealed outputs of a compatible precursor.
This file has no evaluator dependencies. It accepts unlabeled inputs and raw decisions.
"""

import sys, json, ast, hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from clauses14 import verify as refine
from predict14 import frozen, packed, digest


def check(base):
    src = json.loads((base / 'freeze14.json').read_bytes())
    new = json.loads((ROOT / 'freeze14.json').read_bytes())
    for k, v in src.items():
        if digest(base / k) != v:
            raise ValueError('基线文件已更改 ' + k)
        if (
            k
            not in (
                'app/review14.py',
                'docs/desk7.html',
                'docs/review72.js',
                'app/server7.py',
                'scripts/reproduce14.py',
            )
            and new.get(k) != v
        ):
            raise ValueError('模型或规则输入发生变化 ' + k)

    def module(folder):
        return ast.parse((folder / 'app/review14.py').read_text('utf-8-sig'))

    prev = module(base)
    active = module(ROOT)

    def evaluation(tree, expected):
        (fn,) = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == 'evaluate']
        if ast.dump(fn) != ast.dump(ast.parse(expected).body[0]):
            raise ValueError('评估链条不匹配')
        tree.body.remove(fn)

    evaluation(
        prev,
        '''def evaluate(rows, draft, engine, required=True):
        from supplement14 import refine
        from constraint14 import audit
        return audit(rows, draft, refine(rows, draft, core_evaluate(rows, draft, engine, required)))''',
    )
    evaluation(
        active,
        '''def evaluate(rows, draft, engine, required=True):
        from supplement14 import refine
        from constraint14 import audit
        from clauses14 import verify
        return verify(rows, draft, audit(rows, draft, refine(rows, draft, core_evaluate(rows, draft, engine, required))))''',
    )
    if ast.dump(prev) != ast.dump(active):
        raise ValueError('前置核查程序发生变化')


def execute(base, inputs, previous, out, active_lock, source_lock, pred_hash):
    if (
        frozen() != active_lock
        or digest(base / 'freeze14.json') != source_lock
        or digest(previous) != pred_hash
    ):
        raise ValueError('摘要不符')
    check(base)
    src = json.loads(inputs.read_bytes())
    prior = json.loads(previous.read_bytes())
    if (
        prior['code'] != source_lock
        or prior['inputs'] != digest(inputs)
        or not all(set(q) == {'id', 'rows', 'draft'} for q in src)
    ):
        raise ValueError('基线输入不符')
    rows = []
    for q, x in zip(src, prior['records'], strict=True):
        prev = x['result']
        if (
            x['id'] != q['id']
            or prev['v14']['status'] not in ('measured', 'local')
            or not prev['needsHuman']
        ):
            raise ValueError('不得跳过基线失败')
        r = refine(q['rows'], q['draft'], prev)
        before = {n for n in prev['manual']}
        cleared = before - set(r['manual'])
        resolved = {
            f['section']
            for f in r['facts']
            if f.get('authority') == 'clauseVerified' and f['prior']['verdict'] == '人工核查'
        }
        if not r['needsHuman'] or not cleared <= resolved:
            raise ValueError('禁止绕过复核')
        rows.append(dict(id=x['id'], result=r))
    if (
        frozen() != active_lock
        or digest(previous) != pred_hash
        or digest(inputs) != prior['inputs']
    ):
        raise ValueError('执行期间文件变化')
    blob = packed(dict(code=active_lock, inputs=digest(inputs), baseline=pred_hash, records=rows))
    with out.open('xb') as fp:
        fp.write(blob)
    print('sealed', digest(out), len(rows))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('需要启用断言')
    execute(*map(Path, sys.argv[1:5]), *sys.argv[5:])
