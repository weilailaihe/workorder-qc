"""v13.0 sealed protocol. Reuse the historical validators and file format."""

from pathlib import Path
import sys
from blind10 import ROOT, TOTAL, check, load, seal, digest, packed, sets, guarded


import re
import unicodedata


def signature(doc):
    normal = unicodedata.normalize('NFKC', ''.join(doc['draft']))
    return digest(re.sub(r'[\W_]+', '', normal).casefold().encode('utf8'))


def validate_questions(q):
    check(
        not any((q / name).exists() for name in ['score.json', 'predictions.json', 'commit.json']),
        '题干目录只允许题干',
    )
    check(
        {p.name for p in q.glob('*.json')} == {f'Q{i:02}.json' for i in range(1, 11)},
        '仅允许 Q01 到 Q10 的 JSON 文件',
    )
    items, hashes = sets(q, False)
    prior = set(load((ROOT / 'scripts/prior13.json').read_bytes()))
    check(
        not any(signature(x) in prior for x in items),
        '检测到历史及开发阶段已使用的相同报告正文，请重新命题',
    )
    return items, hashes


def ordered(items):
    # Neither the question index, its id nor any answer signature is available to the analyzer.
    return sorted(items, key=signature)


def frozen():
    manifest = (ROOT / 'freeze13.json').read_bytes()
    files = load(manifest)
    actual = {
        p.relative_to(ROOT).as_posix()
        for name in ['app', 'scripts']
        for p in (ROOT / name).rglob('*.py')
    }
    actual.update({'docs/desk7.html', 'docs/desk7.js', 'docs/review72.js'})
    actual.update(
        {
            'scripts/prior102.json',
            'scripts/prior104.json',
            'scripts/prior106.json',
            'scripts/prior12.json',
            'scripts/prior13.json',
        }
    )
    check(set(files) == actual, '代码清单变化，请使用原始快照')
    for name, h in files.items():
        check(digest((ROOT / name).read_bytes()) == h, '冻结文件有改动 ' + name)
    return digest(manifest)


def commit(q, vault, out):
    code = frozen()
    questions, qhash = validate_questions(q)
    labels, ahash = sets(vault, True)
    check({x['id'] for x in questions} == {x['id'] for x in labels}, '题目和答案编号集合不一致')
    check(sum(2 in d['gold'] for d in labels) >= 40, 'D2 风险稿不足 40 份')
    for j in range(1, 11):
        check(
            sum(2 in d['gold'] for d in labels if d['id'].startswith(f'{j:02}-')) >= 4,
            f'第{j}组D2风险稿不足4份',
        )
    return seal(out, packed(dict(code=code, questions=qhash, answers=ahash, count=TOTAL)))


def committed(path, h):
    raw = path.read_bytes()
    check(digest(raw) == h, '承诺文件与原摘要不符')
    c = load(raw)
    check(c['code'] == frozen() and c['count'] == TOTAL, '版本或规模不一致')
    return c


def predict(q, manifest, mhash, out):
    c = committed(manifest, mhash)
    items, sign = validate_questions(q)
    check(sign == c['questions'], '题干已改变')
    from review13 import analyze

    predictions = []
    for item in ordered(items):
        a = analyze(item['rows'], item['draft'])
        predictions.append(dict(id=item['id'], risk=a['local'], manual=a['manual'], facts=a['facts']))
    return seal(out, packed(dict(commit=mhash, predictions=predictions)))


def score(vault, manifest, mhash, result, phash, out):
    c = committed(manifest, mhash)
    raw = result.read_bytes()
    check(digest(raw) == phash, '预测与揭晓前保存的摘要不符')
    before = load(raw)
    check(before['commit'] == mhash, '预测不属于本次封存')
    labels, sign = sets(vault, True)
    check(sign == c['answers'], '答案与封存摘要不符')
    ps = {d['id']: d for d in before['predictions']}
    check(
        len(ps) == len(before['predictions']) == TOTAL and set(ps) == {d['id'] for d in labels},
        '预测集合不完整',
    )
    rows = []
    for d in labels:
        item = ps[d['id']]
        for k in ('risk', 'manual'):
            a = item.get(k)
            check(
                type(a) == list
                and all(type(j) == int and 1 <= j <= 8 for j in a)
                and a == sorted(set(a)),
                '预测段号无效',
            )
        g, p = set(d['gold']), set(item['risk'])
        rows.append(
            dict(
                **d,
                risk=item['risk'],
                manual=item['manual'],
                exact=p == g,
                strictExact=p == g and not item['manual'],
                miss=sorted(g - p),
                extra=sorted(p - g),
            )
        )

    def total(fn):
        return sum(int(fn(set(r['gold']), set(r['risk']), set(r['manual']))) for r in rows)

    counts = dict(
        reports=len(rows),
        exact=sum(r['exact'] for r in rows),
        strictExact=sum(r['strictExact'] for r in rows),
        manual=total(lambda g, p, m: bool(m)),
        manualOnly=total(lambda g, p, m: bool(m) and not p),
        risk=total(lambda g, p, m: bool(g)),
        normal=total(lambda g, p, m: not g),
        TP=total(lambda g, p, m: bool(g and p)),
        TN=total(lambda g, p, m: not g and not p),
        FP=total(lambda g, p, m: not g and bool(p)),
        FN=total(lambda g, p, m: bool(g) and not p),
        riskNoCorrectSection=total(lambda g, p, m: bool(g) and not (g & p)),
        anyMiss=total(lambda g, p, m: bool(g - p)),
        anyExtra=total(lambda g, p, m: bool(p - g)),
        unflaggedRiskWithoutManual=total(lambda g, p, m: bool(g) and not p and not m),
        manualNormal=total(lambda g, p, m: not g and bool(m)),
    )
    counts['riskAnyCorrect'] = total(lambda g, p, m: bool(g & p))
    counts['riskExact'] = total(lambda g, p, m: bool(g) and g == p)
    counts['onlyWrongSections'] = total(lambda g, p, m: bool(g) and bool(p) and not g & p)
    by_section = {}
    for i in range(1, 9):
        by_section[f'D{i}'] = dict(
            TP=total(lambda g, p, m: i in g & p),
            FN=total(lambda g, p, m: i in g - p),
            FP=total(lambda g, p, m: i in p - g),
            manual=total(lambda g, p, m: i in m),
        )
    seal(
        out,
        packed(dict(commit=mhash, prediction=phash, counts=counts, section=by_section, rows=rows)),
    )
    return counts


def main(root):
    guarded()
    q = root / '题干'
    record = root / 'commit.json'
    result = root / 'predictions.json'
    stage = sys.argv[1]
    if stage == 'commit':
        v = Path(
            input('输入个人保管的答案文件夹路径，勿放在题干或项目中 > ').strip().strip('"')
        ).resolve()
        check(
            not v.is_relative_to(root.resolve()) and not v.is_relative_to(ROOT.resolve()),
            '答案须单独保管',
        )
        h = commit(q, v, record)
        print('请在对话中单独保存下列封存摘要，题干可以交付。', h)
    elif stage == 'predict':
        h = input('粘贴原封存摘要 > ').strip()
        print('预测已写入，请在揭晓前单独保存此摘要', predict(q, record, h, result))
    elif stage == 'score':
        h = input('粘贴原封存摘要 > ').strip()
        ph = input('粘贴揭晓前保存的预测摘要 > ').strip()
        v = Path(input('输入原答案文件夹路径 > ').strip().strip('"'))
        print(score(v, record, h, result, ph, root / 'score.json'))
    else:
        raise ValueError('commit | predict | score')


if __name__ == '__main__':
    try:
        main(Path(sys.argv[2]).resolve())
    except (ValueError, OSError, IndexError, KeyError) as exc:
        print('已停止，不覆盖已有结果。', exc)
        sys.exit(1)
