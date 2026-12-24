# Every number and chart used in RESULTS.md, with 95% intervals. Reads trained models; trains only the word-counting baseline.
import os,re,json,numpy as np,torch
from scipy.stats import binomtest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score,precision_recall_fscore_support as prf
from transformers import AutoTokenizer,AutoModelForSequenceClassification as M
HERE=os.path.dirname(os.path.abspath(__file__)); D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"
exec(re.search(r"^GROUP=.*?(?=^tok=)",open(os.path.join(HERE,"train.py"),encoding="utf8").read(),re.M|re.S).group(0))
OLD=os.environ.get("LUMORA_OLD_BERT",D+"old-bert"); old=json.load(open(OLD+"/label_mappings.json"))["encoder"]
dev="cuda" if torch.cuda.is_available() else "cpu"
def read(path):
    tok=AutoTokenizer.from_pretrained(path); net=M.from_pretrained(path,torch_dtype=torch.float16 if dev=="cuda" else torch.float32).to(dev).eval()
    def probs(d):
        o=sorted(range(len(d)),key=lambda i:len(d[i][0])); r=np.zeros((len(d),net.config.num_labels),np.float32)
        with torch.inference_mode():
            for i in range(0,len(o),64):
                j=o[i:i+64]; r[j]=net(**tok([d[k][0] for k in j],return_tensors="pt",padding=True,truncation=True,max_length=128).to(dev)).logits.float().softmax(-1).cpu().numpy()
        return r
    return probs
rng=np.random.default_rng(0)
def ci(ok):  # bootstrap over conversations
    b=ok[rng.integers(0,len(ok),(5000,len(ok)))].mean(1); return [round(float(v),4) for v in(ok.mean(),*np.quantile(b,(.025,.975)))]
S,Q=load("train"); test=dict(zip(("situation","message"),load("test")))
new,bert=read(D+"models/emotion-seed1"),read(OLD); keep=np.array([n in old for n in names]); idx=np.flatnonzero(keep); oid=[old[names[i]] for i in idx]
def words(tr):
    v=TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True); lr=LogisticRegression(C=5,max_iter=200,tol=1e-3).fit(v.fit_transform([t for t,_ in tr]),[y for _,y in tr])
    return v,lr
from joblib import Parallel,delayed
wc,wc25=[(lambda v,lr:lambda d:lr.predict_proba(v.transform([t for t,_ in d])))(*m) for m in Parallel(2)(delayed(words)(x) for x in(S+Q,[x for x in S+Q if keep[x[1]]]))]; out={"shared_labels":[names[i] for i in idx]}
for u,d in test.items():
    y=np.array([k for _,k in d]); p=new(d); w=wc(d); r=out[u]={"n":len(y)}
    grp=lambda q:np.stack([q[:,G==k].sum(1) for k in range(8)],1).argmax(1)
    for n,q in(("roberta",p),("words",w)):
        r[n]={"acc32":ci(q.argmax(1)==y),"f1_32":round(f1_score(y,q.argmax(1),average="macro"),4),"acc8":ci(grp(q)==G[y]),"f1_8":round(f1_score(G[y],grp(q),average="macro"),4)}
    m=keep[y]; e=[x for x,k in zip(d,m) if k]; t=y[m]
    a={"roberta":idx[p[m][:,idx].argmax(1)],"bert":idx[bert(e)[:,oid].argmax(1)],"words":idx[wc25(e).argmax(1)]}
    r["shared25"]={"n":int(m.sum()),**{n:{"acc":ci(q==t),"f1":round(f1_score(t,q,average="macro"),4)} for n,q in a.items()}}
    for other in("bert","words"):
        x,z=a["roberta"]==t,a[other]==t; b,c=int((x&~z).sum()),int((z&~x).sum()); r["shared25"]["mcnemar_vs_"+other]={"only_roberta_right":b,"only_other_right":c,"p":binomtest(b,b+c).pvalue}
    P,R,F,N=prf(y,p.argmax(1),labels=range(32),zero_division=0); r["per_feeling"]={names[i]:{"precision":round(P[i],3),"recall":round(R[i],3),"f1":round(F[i],3),"n":int(N[i])} for i in range(32)}
    # The rule Lumora uses: nothing if the top group is pleasant but under 90%; else the feeling at 60%, else its group at 60%
    g=np.stack([p[:,G==k].sum(1) for k in range(8)],1); f,top,sure=p.argmax(1),g.argmax(1),g.max(1)
    may=(top!=gn.index("positive"))|(sure>=.9); fine=may&(p.max(1)>=.6); group=may&~fine&(sure>=.6); said=fine|group; ok=np.where(fine,f==y,top==G[y])
    r["rule"]={"names_something":round(said.mean(),4),"exact_feeling":round(fine.mean(),4),"right_when_named":round(ok[said].mean(),4)}
json.dump(out,open(os.path.join(HERE,"tables.json"),"w"),indent=1,default=float)
for u in test: print(u,json.dumps({k:v for k,v in out[u].items() if k!="per_feeling"},default=float))
