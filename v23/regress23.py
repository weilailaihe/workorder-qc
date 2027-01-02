from protocol import *
from prompts import engine
from validate import stats
def run():
 out={}
 for j in ('first','second'):
    f=H/j/'proof'; a,q,p=[get(f/(z+'.json'))for z in ('answers','questions','predictions')]
    x=engine([dict(order=o,answer=r['direct'],review=r['review'])for o,r in zip(q,p)])
    z=stats(a,[dict(**v,direct=b['direct'])for v,b in zip(x,p)])
    out[j]={k:z[k]for k in ['offline','online','exact','paired','assistedErrors']}
    print(j,z['offline']['correct'],z['offline']['danger'],z['online']['correct'],z['online']['danger'],z['paired']['lower'],z['exact'])
 return out
if __name__=='__main__':run()
