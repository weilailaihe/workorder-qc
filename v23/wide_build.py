"""Build the interactive public round comparison. No network requests."""
from arena import *
import subprocess,sys
def build(folder):
  s=get(folder/'wide.json');sub=get(folder/'cohort.json');m=get(folder/'gauge-test.json')
  q,_=inputs()
  ids={i:x['receipt']['tail'] for x in get(H/'proof/receipts.json') if x['kind']=='main'for i in x['indices']}
  # Check all reused labels against the original main model responses.
  original={i:y for x in get(H/'proof/receipts.json') if x['kind']=='main' for i,y in zip(x['indices'],x['results'],strict=True)}
  check={}
  for g,arm,tail,labels in sub['answers']:
      for i,label in enumerate(labels):check.setdefault(g*6+i,{})[arm]=[tail,*label]
  last=None
  for x in s['records']:
      if x['g']!=last:
          last=x['g'];t,focus,anchors,rows=prepare(last,2496,'raw');lookup={i[0]:i for i in rows}
          if last==s['records'][0]['g']:
              template=dict(rows=rows,asks=[[q[i][k]for k in ['lot','station','part','rev']]for i in focus])
      assert original[x['i']]==x['mapped'][1]
      src=lookup[x['anchor']]
      matched=check.get(last*6+focus.index(x['i']))
      if matched:x['match']=matched
      x.update(key=src[1:5],seq=src[5],text=src[6],topic=TASKS[x['topic']])
      x['mapped'].extend([None,None,ids[x['i']]])
      for a in ['raw','sorted']:
          alt=lookup.get(x[a][0])
          if alt and alt!=src:x[a+'Alt']=' / '.join(map(str,alt[1:]))
  p=dict(transitions=sub['transitions'],topic=sub['topic'],data=s['records'],score=s['score'],missing=800-len(s['groups']),controls=sub['controls'],positions=sub['positions'],intervals=sub['intervals'],gauge=m,template=template)
  if m['spot']['total']:
      from gauges23 import audit,generate
      choice=next(((x['j'],i)for x in m['spot']['examples'] if x.get('reason8')for i,v in enumerate(x['tags']) if v=='跨批重号' and x['reason8'][1][i]=='1'and x['y'][i]=='0'),None)
      j=choice[0] if choice else m['spot']['examples'][0]['j']
      _,windows,rows,y,asks,tags,focus=audit(j,m['rows'],'log8')
      truth=generate(j,m['rows'],'aslogged')[3]
      i=choice[1] if choice else next(i for i,t in enumerate(tags)if t=='跨批重号')
      k=next(z for z,r in enumerate(rows)if r[:2]==asks[i])
      if choice:assert j==75 and rows[k][:2]==['L20530','P5289']
      p['trial']=dict(j=j,rows=rows,alerts=windows,truth=truth,k=k)
  def text(name):return (H/name).read_text('utf-8-sig')
  page=text('wide.tpl').replace('/*INDEX*/','\n'.join(text(f) for f in ['link23.js','field/engine.js','scale.js','field/scope.js','field/chain.js','recheck.js'])).replace('/*DATA*/','const DATA='+compact(p).replace('<',r'\u003c')+';').replace('/*SCRIPT*/',text('wide.js'))
  for part in page.split('<script>')[1:]:subprocess.run(['node','--check'],input=part.split('</script>')[0].encode(),check=True)
  return page
if __name__=='__main__':
 if '--draft'in sys.argv:
    path=H/'web/wide.html'
    path.write_text(build(H/'private/extra'),'utf8',newline='\n')
    print(path.stat().st_size)
 else:
    assert build(H/'evidence')==(H.parent/'docs/v23/wide.html').read_text('utf8')
    print('Comparison page verified')