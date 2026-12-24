# Tests the emotion model on public data it was probably built from, split by split, next to simple baselines.
import os,json,sys,numpy as np,pandas as pd,torch
from sklearn.metrics import accuracy_score as acc,f1_score,confusion_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from transformers import AutoTokenizer,AutoModelForSequenceClassification as M
D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"; R=D+"old-bert"; enc=json.load(open(R+"/label_mappings.json"))["encoder"]; names=sorted(enc,key=enc.get)
def ed(s):
    rows=[l.rstrip("\n").split(",") for l in open(D+f"data/ed/empatheticdialogues/{s}.csv",encoding="utf8")][1:]
    d=pd.DataFrame([r[:6] for r in rows],columns="conv idx label prompt spk text".split())
    for c in("prompt","text"): d[c]=d[c].str.replace("_comma_",",")
    d["idx"]=d.idx.astype(int); return d
tok=AutoTokenizer.from_pretrained(R); net=M.from_pretrained(R,torch_dtype=torch.float16).cuda().eval()
@torch.no_grad()
def probs(texts):
    o=np.argsort([len(t) for t in texts]); out=np.zeros((len(texts),len(names)),np.float32)
    for i in range(0,len(o),64):
        j=o[i:i+64]; b=tok([texts[k] for k in j],return_tensors="pt",padding=True,truncation=True,max_length=256).to("cuda")
        out[j]=net(**b).logits.float().softmax(-1).cpu().numpy()
    return out
S={s:ed(s) for s in("train","valid","test")}
print("rows",{s:len(d) for s,d in S.items()},"| labels in data but not in model:",sorted(set(S["train"].label)-set(names)))
known=[n for n in names if n in set(S["train"].label)]; ki=[enc[n] for n in known]
print(len(known),"shared labels; model-only labels:",[n for n in names if n not in known])
same={"anxiety":"anxious","depression":"depressed","anger":"angry","anger-management":"angry","loneliness":"lonely"}
res={}; keep={}
for s in S:
    for unit in("situation","message","reply"):
        d=S[s]; d=d[d.label.isin(known)]
        d=d.drop_duplicates("conv") if unit=="situation" else d[d.idx==1] if unit=="message" else d[d.idx==2]
        if s=="train": d=d.sample(5000,random_state=0)
        x=d.prompt.tolist() if unit=="situation" else d.text.tolist(); y=d.label.to_numpy(); p=probs(x)
        a=np.array(names)[p.argmax(1)]; b=np.array(known)[p[:,ki].argmax(1)]; m=np.array([same.get(k,k) for k in a])
        top3=np.mean([enc[t] in q for t,q in zip(y,np.argsort(-p,1)[:,:3])])
        r=dict(n=len(y),acc55=acc(y,a),acc_synonyms=acc(y,m),acc25=acc(y,b),f1_25=f1_score(y,b,average="macro"),top3=top3,conf=float(p.max(1).mean()))
        res[s+"/"+unit]=r; print(s,unit,{k:round(float(v),4) for k,v in r.items()},flush=True); keep[s,unit]=(x,y,p,b)
x,y,p,b=keep["test","situation"]
print("confidence cut-off -> share kept, accuracy"); c=p.max(1); a=np.array(names)[p.argmax(1)]
for t in(0,.3,.5,.7,.9): k=c>=t; print("  ",t,round(k.mean(),3),round(acc(y[k],a[k]),3))
tr=S["train"]; tr=tr[tr.label.isin(known)].drop_duplicates("conv"); v=TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True)
lr=LogisticRegression(C=5,max_iter=300,n_jobs=4).fit(v.fit_transform(tr.prompt),tr.label); q=lr.predict(v.transform(x))
maj=tr.label.mode()[0]; res["baseline_tfidf"]=dict(acc=acc(y,q),f1=f1_score(y,q,average="macro")); res["baseline_majority"]=dict(acc=float(np.mean(y==maj)))
print("TF-IDF + logistic regression",res["baseline_tfidf"],"| majority",res["baseline_majority"])
cm=confusion_matrix(y,b,labels=known); np.fill_diagonal(cm,0)
print("top confusions",[(known[i],known[j],int(cm[i,j])) for i,j in zip(*np.unravel_index(np.argsort(-cm,None)[:14],cm.shape))])
# Therapy topics
cc=pd.read_csv(D+"data/counsel/counsel.csv"); cc=cc.drop_duplicates("questionID"); print("counsel columns",list(cc.columns),len(cc)); print(cc.topic.value_counts().to_dict())
cc=cc[cc.topic.isin(names)]; t=(cc.questionTitle.fillna("")+" "+cc.questionText.fillna("")).tolist(); P=probs(t); a=np.array(names)[P.argmax(1)]
res["counsel"]=dict(n=len(cc),acc55=acc(cc.topic,a)); print("counsel",res["counsel"])
json.dump(res,open(D+"old-bert.json","w"),indent=1,default=float)
