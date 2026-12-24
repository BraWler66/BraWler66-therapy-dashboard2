# The word-counting baseline on exactly the same 32 labels and 8 groups as the new model.
import os,ast,re,numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score as acc,f1_score
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"train.py"),encoding="utf8").read(); D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"
exec(re.search(r"^GROUP=.*?(?=^tok=)",src,re.M|re.S).group(0))
s,m=load("train"); v=TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True); tr=s+m
X=v.fit_transform([t for t,_ in tr]); lr=LogisticRegression(C=5,max_iter=200).fit(X,[y for _,y in tr])
for n,d in zip(("situation","message"),load("test")):
    P=lr.predict_proba(v.transform([t for t,_ in d])); y=np.array([k for _,k in d]); a=P.argmax(1); g=np.stack([P[:,G==i].sum(1) for i in range(8)],1).argmax(1)
    print("BASELINE",n,dict(acc32=round(acc(y,a),4),f1_32=round(f1_score(y,a,average="macro"),4),acc8=round(acc(G[y],g),4),f1_8=round(f1_score(G[y],g,average="macro"),4)))
