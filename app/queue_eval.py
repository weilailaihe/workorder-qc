"""Retrospective grouped queue test. No production thresholds or network calls.
Run from project root with python app/queue_eval.py magnetic.zip [new-result.json].
Use the exact magnetic source revision in docs/field.md. No source pictures are saved.
"""
import hashlib, json, math, sys, zipfile
from pathlib import Path
import cv2
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from threadpoolctl import threadpool_limits
from crossline import prep, model


def residuals(img):
    # Avoid border ridges. Look for localized bright/dark residuals at several scales.
    g = cv2.resize(img, (320, 160), interpolation=cv2.INTER_AREA).astype(np.float32)
    out = []
    for sigma in (1.5, 4., 10.):
        bg = cv2.GaussianBlur(g, (0, 0), sigma)
        diff = (g-bg)[8:-8, 16:-16]
        for d in (diff, -diff):
            v = np.maximum(d, 0.)
            out.extend(np.percentile(v, [75, 95, 99, 99.5, 99.9, 100]))
            out.extend([v.std(), np.mean(v > 12)])
            for n in (5, 15):
                box = cv2.blur(v, (n, n))
                out.extend([box.max(), np.percentile(box, 99.5)])
    return out


def evaluate(archive):
    cv2.setNumThreads(1)
    keys, thumbs, labels, raw, detail = [], [], [], [], []
    with zipfile.ZipFile(archive) as z:
        for name in sorted(z.namelist()):
            if '/Imgs/exp1_' not in name or not name.endswith('.jpg'):
                continue
            b = z.read(name)
            g = cv2.imdecode(np.frombuffer(b, np.uint8), 0)
            t = cv2.resize(g, (24, 24), interpolation=cv2.INTER_AREA).astype(float).ravel()
            thumbs.append(t-t.mean())
            keys.append(hashlib.sha256(b).hexdigest())
            labels.append(int('MT_Free/' not in name))
            raw.append(prep(g))
            detail.append(residuals(g))
    assert len(set(keys)) == len(keys) == 221 and sum(labels) == 64
    groups = np.arange(len(keys))
    for i, j in zip(*np.where(np.triu(cosine_similarity(thumbs) >= .98, 1))):
        groups[groups == groups[j]] = groups[i]
    fold = np.array([int(min(keys[i] for i in np.where(groups == g)[0])[:8], 16) % 5 for g in groups])
    labels = np.array(labels)
    keys = np.array(keys)
    results = []
    for f in range(5):
        test = fold == f
        assert not set(groups[test]) & set(groups[~test])
        k = math.ceil(test.sum() * .2)
        r = dict(fold=f, n=int(test.sum()), defects=int(labels[test].sum()), budget=k)
        for name, X in [('original', np.array(raw)), ('residual', np.array(detail))]:
            classifier = model(X[~test], labels[~test])
            score = classifier.predict_proba(X[test])[:, 1]
            # Digest breaks ties independently of label and source directory.
            ix = np.lexsort((keys[test], -score))
            r[name] = int(labels[test][ix[:k]].sum())
        results.append(r)
    total = {k: sum(r[k] for r in results) for k in results[0] if k != 'fold'}
    total['random_expected'] = round(sum(r['budget']*r['defects']/r['n'] for r in results), 2)
    return dict(groups=int(len(set(groups))), folds=results, total=total)


if __name__ == '__main__':
    with threadpool_limits(limits=1):
        result = evaluate(sys.argv[1])
    s = json.dumps(result, ensure_ascii=False, indent=2)
    print(s)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(s+'\n', encoding='utf8')

