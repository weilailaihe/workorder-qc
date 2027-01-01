from pathlib import Path
import json,hashlib,sys
from collections import Counter
root=Path(__file__).resolve().parents[1]
fixtures=root/'scripts'/'fixtures16'
evidence=root/'docs'/'evidence16'
sys.path[:0]=[str(root/'app'),str(root/'scripts')]
def read(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(offline=False,history=True):
    from predict14 import frozen
    release=frozen()
    index=read(fixtures/'index.json')
    counts=Counter()
    before=Counter()
    if offline:
        import review14
    class InferenceRequired(Exception):pass
    class NoModel:
        def start(self):raise InferenceRequired()
    for name,meta in index.items():
        home=fixtures/name
        for f,expected in meta['files'].items():assert digest(home/f)==expected,(name,f)
        docs=read(home/'questions.json')
        expected=read(home/'references.json')
        original=read(home/'original.json') if 'original.json' in meta['files'] else None
        assert len(docs)==len(expected)==meta['count'] and {v['id']for v in docs}==set(expected)
        if history:
            p=read(evidence/'checks'/(name+'.json'))
            assert p['inputs']==digest(home/'questions.json') and p['code']==release
            assert [v['id']for v in p['rows']]==[v['id']for v in docs]
            print(name,len(docs),sum(bool(v['open'])for v in p['rows']),'pending')
            for x in p['rows']:
                key=x['id']
                assert x['needsHuman'] is True and x['route'] in ('measured','local')
                assert sorted(set(x['risks']))==x['risks']
                counts['documents']+=1
                match=x['risks']==expected[key]
                counts['match']+=match
                counts['strict']+=match and not x['open']
                counts['pending']+=bool(x['open'])
                if original:
                    before['originalAsSets']+=set(original[key])==set(x['risks'])
                    before['originalAsLists']+=original[key]==x['risks']
                    before['changed']+=original[key]!=expected[key]
        if offline:
            for row in docs:
                try:out=review14.evaluate(row['rows'],row['draft'],NoModel())
                except InferenceRequired:
                    counts['requiresLocalModel']+=1
                    continue
                assert out['needsHuman'] is True
                counts['singleProcess']+=1
                counts['singleMatch']+=out['local']==expected[row['id']]
                counts['singlePending']+=bool(out['manual'])
    print('Results',dict(counts))
    if history:
        print('Switch original labels',dict(before))
        assert before==Counter(originalAsSets=314,originalAsLists=308,changed=12)
        assert counts['match']==counts['documents']==2160
        for name in ['historical','transfer']:
            x=read(evidence/'checks'/(name+'.json'))
            assert x['code']==release
            tally=Counter()
            for row in x['rows']:
                v=set(row['risks']);g=set(row['ref']);pending=row['open']
                tally.update(dict(n=1,exact=int(g==v),strict=int(g==v and not pending),pending=int(bool(pending)),
                                  extra=int(bool(v-g)),miss=int(bool(g-v))))
            assert dict(tally)==x['summary']
            print(name,dict(tally))
    if offline:assert counts['singleMatch']==counts['singleProcess']
if __name__=='__main__':
    import argparse
    if not __debug__:raise RuntimeError('Do not disable assertions')
    p=argparse.ArgumentParser(description='Verify the local ledger or repeat CPU-only predictions. No API, no tokens.')
    p.add_argument('--replay',action='store_true',help='also evaluate fresh CPU-only predictions without a model, may take minutes')
    p.add_argument('--inputs',action='store_true',help='only check public synthetic files, before a new run')
    args=p.parse_args()
    verify(args.replay,not args.inputs)
