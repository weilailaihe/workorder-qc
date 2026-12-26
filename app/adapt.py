"""Paired validation of target-grade onboarding. Each target fold supplies labels once."""
from steel import X,y,fit,metrics,root,StratifiedKFold,np,json
def evaluate_adaptation():
    results={}
    for col,name in [(7,'A300'),(8,'A400')]:
        target=np.where(X[:,col]==1)[0]
        other=np.where(X[:,col]==0)[0]
        folds=[target[te] for tr,te in StratifiedKFold(n_splits=5,shuffle=True,random_state=42).split(target,y[target])]
        baseline=fit(other)
        before=baseline.predict_proba(X)[:,1]
        details=[]
        for j,cal in enumerate(folds):
            test=np.setdiff1d(target,cal)
            assert not np.intersect1d(test,np.r_[cal,other]).size
            after=fit(np.r_[cal,other]).predict_proba(X[test])[:,1]
            details.append(dict(fold=j+1,added=len(cal),before=metrics(y[test],before[test]),after=metrics(y[test],after)))
        results[name]=details
        for typ in ['before','after']:
            print(name,typ,[(r['added'],r[typ]['precision'],r[typ]['recall']) for r in details])
    (root/'adapt-results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
if __name__=='__main__':evaluate_adaptation()

