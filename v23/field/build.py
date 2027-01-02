"""Recreate the exact three public application views and interactive receipt comparison."""
from pathlib import Path
import sys,shutil,tempfile,subprocess,json
a=Path(__file__).resolve().parent
v=a.parent
sys.path.insert(0,str(v))
from shift import records,selection,decoded
from protocol import compact,get
def read(f):return f.read_text('utf-8-sig')
def dataset():
    q,p,y,attempts=[get(v/'proof'/(i+'.json'))for i in ['questions','predictions','answers','shift-attempts']]
    by={(x['i'],x['m']):x for x in attempts}
    def meta(i,k):
        row=by[i,k];picked,label=decoded(row['response'],k)
        return dict(raw=row['response'],picked=picked,label=label,**{n:row['receipt'][n]for n in ['seconds','fee','tail']})
    out=[]
    for i in selection(q)[:24]:
        j=p[i]['line'];o=q[i];base=dict(o,notes=[])
        data=dict(base=base,role=o['notes'][j-1]['role'],single=meta(i,'single'),y=y[i]['y'])
        assert data['single']['label']==data['y']
        for k in ('32','192'):
            rows,anchor,key=records(q,i,int(k),j)
            data['key']=key;data[k]=dict(rows=rows,correct=anchor,**meta(i,k))
        out.append(data)
    return out
def build(write=False):
    web=v/'web' if (v/'web/index.html').exists() else v.parent/'docs/v23'
    with tempfile.TemporaryDirectory()as tmp:
        t=Path(tmp)
        for folder in [v,a]:
            for f in folder.iterdir():
                if f.suffix in ('.js','.json','.tpl')or f.name=='assemble.py':shutil.copyfile(f,t/f.name)
        (t/'dispatch.js').write_text(read(a/'handoff.js')+'\n'+read(a/'shift.js')+'\n'+read(a/'dispatch.js'),'utf8')
        link='<a href="lab.html">双班对照</a><a href="inspect.html">看错例</a><a href="wide.html">批量实测</a>'
        for f,anchor in [('index.tpl','<a href="review.html">'),('trace.tpl','<a href="review.html">')]:
            (t/f).write_text(read(t/f).replace(anchor,link+anchor,1).replace('v23.0','v23.1'),'utf8')
        subprocess.run([sys.executable,'-B','-X','utf8','assemble.py'],cwd=t,check=True)
        base=['engine.js','scope.js','signals.js','language.js','flow.js','scale.js','chain.js','lab.js']
        scripts='\n'.join(read(t/f) for f in base)
        for key,fn in [('weights31','weights'),('lex31','lexicon')]:
            scripts+='\nconst '+key+'='+compact(get(t/(fn+'.json'))).replace('<',r'\u003c')+';'
        ids={'YC-100018','YC-100362','YC-101342'}
        archive=[]
        for o,y,z in zip(*(get(v/'proof'/(n+'.json'))for n in ['questions','answers','predictions'])):
            if o['id'] in ids:
                archive.append(dict(doc=o,source=o['notes'][z['line']-1]['text'],local=z['local'][2],cloud=z['code'][2],target=y['y']))
        assert len(archive)==3
        scripts+='\nconst archive31='+compact(archive).replace('<',r'\u003c')+';'
        lab=read(a/'lab.tpl').replace('/*SOURCES*/',scripts).replace('/*PLAY*/',read(a/'play.js'))
        (t/'web/lab.html').write_text(lab,'utf8',newline='\n')
        data=dataset()
        payload=compact(data).replace('<',r'\u003c')
        view=read(a/'inspect.tpl').replace('/*ENGINE*/',read(a/'engine.js')).replace('/*DATA*/','const packs='+payload+';').replace('/*SCRIPT*/',read(a/'explore.js'))
        (t/'web/inspect.html').write_text(view,'utf8')
        subprocess.run(['node','-e',"""const {locate,economics}=require('./explore'),a=require('node:assert/strict'),p=JSON.parse(require('fs').readFileSync(0,'utf8'));
        a.equal(p.length,24);
        for(let s of [32,192]){
           a.equal(p.filter(x=>x[s].picked===x[s].correct&&x[s].label===x.y).length,s===32?21:8);
           for(let x of p){
             const r=locate(x,s);a.equal(r.hit[0],x[s].correct);a.equal(locate(x,s,true).hit,null);
             for(let i=0;i<12;i++){
               const rows=x[s].rows, moved=rows.slice(i).concat(rows.slice(0,i)).reverse();
               a.equal(locate({...x,[s]:{...x[s],rows:moved}},s).hit[0],x[s].correct)
             }
           }
        }
        let b=economics([300,20,300,15,80,0,799,3000,0,.015]);a.equal(b.net,-733.5);a.equal(b.breakeven,850.125);a.equal(economics([300,100,0,0,80,0,799,3000,0,0]).net,-1049);
        """],cwd=t,check=True,input=payload.encode())
        for f in (t/'web').glob('*.html'):
            dest=web/f.name
            if write:dest.write_text(read(f),'utf8',newline='\n')
            assert read(dest)==read(f),dest
        print('5 release views match source. 48 paired lookups, 48 conflicts, 576 order permutations, buy/build examples verified.')
if __name__=='__main__':build('--write'in sys.argv)