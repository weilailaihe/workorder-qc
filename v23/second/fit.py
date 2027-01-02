"""Fit only on checked, deduplicated training records. No acceptance data."""
import os
for k in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:os.environ[k]='2'
from protocol import *
from collections import Counter
import unicodedata,sys
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
P=H/'private'
def clean(k,t):return '第'+str(k)+'类'+re.sub('[^a-z0-9一-鿿#]','',re.sub(r'\d+','#',unicodedata.normalize('NFKC',t).lower()))
def corpus():
 rows={};conflicts=set();total=good=0
 for folder in ['train','hard']:
    for p in sorted((P/folder).glob('*.json')):
        data=get(p)
        for (k,y,_,_),a,b in zip(data['src'],data['items'],data['passed']):
            total+=1
            if not b:continue
            good+=1;key=(k,a)
            if key in rows and rows[key]!=y:conflicts.add(key)
            rows[key]=y
 return [[k,t,y]for (k,t),y in rows.items()if(k,t)not in conflicts],dict(total=total,checked=good,conflicts=len(conflicts))
def fit(records):
 x=[clean(k,t)for k,t,y in records];y=['齐缺查'.index(y)for k,t,y in records]
 vec=TfidfVectorizer(ngram_range=(1,4),min_df=2,sublinear_tf=False,binary=True,analyzer='char',lowercase=False,max_features=22000)
 f=vec.fit_transform(x);m=LogisticRegression(C=13,max_iter=240,solver='lbfgs',tol=.00004,class_weight='balanced').fit(f,y)
 return dict(v={t:[round(i,5),*map(lambda u:round(float(u),5),w)]for t,i,w in zip(vec.get_feature_names_out(),vec.idf_,m.coef_.T)},base=m.intercept_.tolist(),positive=.80,other=.50)
def infer(args):
 raw=subprocess.check_output(['node',str(H/'infer.cjs')],input=''.join(compact(x)+'\n' for x in args).encode())
 return [json.loads(i)for i in raw.splitlines()]
def regression():
 results={}
 for j in ['first','second']:
    w=H.parent/'v22/proof'/j
    o=get(w/'questions.json');truth=[x[1]for x in get(w/'answers.json')]
    pred=infer([dict(order=i) for i in o])
    pairs=list(zip(truth,[x['local'][2]for x in pred]))
    results[j]=dict(n=len(o),correct=sum(a==b for a,b in pairs),danger=sum(a!='齐'and b=='齐'for a,b in pairs),defer=sum(a!='查'and b=='查'for a,b in pairs),confusion=dict(Counter(a+b for a,b in pairs)))
    save(P/('known-'+j+'.json'),[[y,x,z]for y,x,z in zip(truth,o,pred)])
 return results
if __name__=='__main__':
 data,meta=corpus();save(P/'fitrows.json',data);print(meta,len(data),flush=True)
 lex=fit(data);save(H/'lexicon.json',lex)
 score=regression();print(score)
 save(P/'fit.json',dict(**meta,unique=len(data),fingerprint=hashdata(data),features=len(lex['v']),known=score))
