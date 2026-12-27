"""UCI Wine Quality (Cortez et al., 2009), CC BY 4.0, DOI 10.24432/C56S3T."""
import csv,hashlib,sys,zipfile
from pathlib import Path
import numpy as np
from scipy.stats import rankdata
from scipy.special import expit
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

def train(path,out):
    if hashlib.sha256(path.read_bytes()).hexdigest()!='3ed56667f4b828242bd732d7d1dd7f2861e54432239d7fa63877014cbb0304d4':
        raise ValueError('unexpected dataset archive')
    with zipfile.ZipFile(path) as z:
        parts=[np.loadtxt(z.open('winequality-'+k+'.csv'),delimiter=';',skiprows=1) for k in ('red','white')]
    a=np.vstack(parts)
    assert a.shape==(6497,12) and np.isfinite(a).all()
    x,y=a[:,:-1],a[:,-1]<=5
    group=np.unique(x,axis=0,return_inverse=True)[1].ravel()
    color=np.repeat(['red','white'],[len(k) for k in parts])
    scores=np.full((len(x),2),np.nan)
    for fold,(tr,te) in enumerate(GroupKFold(5,shuffle=True,random_state=42).split(x,y,group)):
        assert not set(group[tr]).intersection(group[te])
        for name in ['red','white']:
            u=tr[color[tr]==name];v=te[color[te]==name]
            scale=StandardScaler().fit(x[u])
            lr=LogisticRegression(C=1,solver='liblinear',max_iter=2000,random_state=42)
            lr.fit(scale.transform(x[u]),y[u])
            scores[v,0]=1-expit(np.sum(scale.transform(x[v])*lr.coef_[0],axis=1)+lr.intercept_[0])
            rf=RandomForestClassifier(n_estimators=200,min_samples_leaf=5,random_state=42,n_jobs=1)
            scores[v,1]=rf.fit(x[u],y[u]).predict_proba(x[v])[:,0]
        print('fold',fold+1,len(te),flush=True)
    assert np.isfinite(scores).all()
    percentile=np.zeros(len(x))
    for name in ['red','white']:
        m=color==name
        percentile[m]=rankdata(scores[m,0])/m.sum()
    print('rows, groups, targets',len(y),len(set(group)),int(y.sum()))
    with out.open('x',newline='') as h:
        w=csv.writer(h)
        w.writerow(['id','bad','group','stratum','Logistic','Forest','WithinRank','RoundedForest'])
        for i,(l,r) in enumerate(scores):
            w.writerow([f'row{i:05d}',int(y[i]),group[i],color[i],l,r,percentile[i],round(float(r),1)])

if __name__=='__main__':
    with threadpool_limits(limits=1):
        train(Path(sys.argv[1]),Path(sys.argv[2]))
