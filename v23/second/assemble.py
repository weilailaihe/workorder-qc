from pathlib import Path
import json
H=Path(__file__).resolve().parent
def read(name):return (H/name).read_text('utf-8-sig')
def val(name):return json.loads(read(name))
def enc(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
def build():
    web=H/'web';web.mkdir(exist_ok=True)
    replay={str(j):val('private/replay-%s.json'%j) for j in (0,2,3)} if (H/'private/replay-0.json').is_file() else val('replays.json')
    if not (H/'proof/freeze.json').exists():(H/'replays.json').write_text(enc(replay),'utf8')
    if (H/'private/corrected-3.json').exists():
        replay['3']['revision']=val('private/corrected-3.json')
        (H/'replays.json').write_text(enc(replay),'utf8')
    if (H/'private/validation/prediction-commit.json').exists():
        m=val('private/validation/predictions.json')
        x=m['details']['assist'][0]
        c=m['calls'][0]
        if x['claim']and c[:3]==['assist',0,1]:
            replay['4']=dict(order=val('private/validation/questions.json')[0],claim=x['claim'],ref=x['ref'],receipts=c[3],model=replay['3']['model'],statement=True,approved=False)
            (H/'replays.json').write_text(enc(replay),'utf8')
    study=read('trial.tpl').replace('/*ENGINE*/',read('engine.js')).replace('/*TRIAL*/','const SAMPLES='+enc(val('samples.json'))+';\n'+read('scope.js')+'\n'+read('scale.js')+'\n'+read('trial.js'))
    (web/'study.html').write_text(study,'utf8')
    app=read('index.tpl')
    trace=read('trace.tpl').replace('/*STYLE*/',app.split('<style>')[1].split('</style>')[0])
    modules=[read(n+'.js')for n in ('engine','scope','scale','chain','exchange','dispatch')]
    (web/'trace.html').write_text(trace.replace('/*SCRIPT*/','const sample='+enc(val('samples.json')[0])+';\n'+'\n'.join(modules)),encoding='utf8')
    data=f"const LEX23={enc(val('lexicon.json'))},WEIGHTS={enc(val('weights.json'))},SAMPLES={enc(val('samples.json'))},REPLAYS={enc(replay)};"
    for tag,script in [('ENGINE',read('engine.js')),('DATA',data),('APP',read('signals.js')+'\n'+read('language.js')+'\n'+read('scale.js')+'\n'+read('reason.js')+'\n'+read('scope.js')+'\n'+read('flow.js')+'\n'+read('board.js')+'\n'+read('roi.js')+'\n'+read('app.js'))]:
        assert '</script' not in script.lower()
        app=app.replace('/*'+tag+'*/',script)
    (web/'index.html').write_text(app,encoding='utf8',newline='\n')
if __name__=='__main__':build()