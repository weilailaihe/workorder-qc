"""Freeze → generate → seal → predict → commit → score. Stage scripts enforce boundaries.
Run only once for a specific dataset. A check of a sealed dataset never calls a model.
"""
from protocol import *
from datetime import datetime,timezone,timedelta
F=H/'proof'
core_files='engine.js signals.js language.js lexicon.json weights.json scope.js infer.cjs chain.js exchange.js flow.js roi.js criterion.py guard.py verdict.py factory.py sealing.py prompts.py validate.py protocol.py service.py create_exam.py predict23.py material.py fit.py shift.py audit_shift.py audit_generation.py app.js index.tpl dispatch.js board.js trace.tpl reason.js flow_lab.cjs scale.js pressure.cjs baseline.py property_lab.py alternative.py four.py delta_profile.py delta_profile.cjs assemble.py samples.json replays.json safety.cjs property.cjs check_service.py trial.js trial.tpl bind_training.py partition.cjs repaired.py regress23.py'.split()
def now():return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')
def fingerprint(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sources():return {f:fingerprint(H/f)for f in core_files}
def verified():
 lock=get(F/'freeze.json')
 assert lock['code']==sources(),'prediction code changed'
 return lock
def commit(name,payload):
 path=F/(name+'.json');path.parent.mkdir(exist_ok=True,parents=True)
 with path.open('x',encoding='utf8',newline='\n')as f:f.write(compact(payload))
 return fingerprint(path)
def stage1():
 import secrets
 info=get(H/'private/fit.json')
 assert info['unique']>=16000
 assert hashdata(get(H/'private/provenance.json'))==info['provenance']
 commit('provenance',get(H/'private/provenance.json'))
 commit('freeze',dict(t=now(),code=sources(),training=info,seed=secrets.randbits(60),
 n=4800,previous=fingerprint(H/'second/proof/opened.json'),columns=['隔离','签批','复验','让步'],each=400,classes=['齐','缺','查'],strata={'program':2400,'rewrite':2400},
 protocol='New confirmation, different source facts and products. Prior attempts retained under first and second. Last prespecified assessment. Freeze before authoring. No use of acceptance labels by predictor. No retries of paid calls. Missing or malformed answers remain invalid.',
 grouping='topic + original scenario subtype including fact status; pooled across variable values and products. Paired resampling 10000 draws.',
 secondary="First 120 distinct located texts in shuffled order, live style single. First 24 also in 32 and 192 documents. No truth used in selection.",targets=dict(offline=.8,excessDefer=.20,invalid=.005,pairedLower=-.01,deterministic=1,extraDanger=0)))
def unlock(name,sha):
 path=F/(name+'.json');assert fingerprint(path)==sha
 return get(path)
if __name__=='__main__':stage1()
