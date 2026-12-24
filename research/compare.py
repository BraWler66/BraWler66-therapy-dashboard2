# Old and new emotion model on the same 25 shared labels, and the rule Lumora will use to name a feeling.
import os,re,json,numpy as np,torch
from sklearn.metrics import accuracy_score as acc,f1_score
from transformers import AutoTokenizer,AutoModelForSequenceClassification as M
D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"; exec(re.search(r"^GROUP=.*?(?=^tok=)",open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"train.py"),encoding="utf8").read(),re.M|re.S).group(0))
old=json.load(open(D+"old-bert/label_mappings.json"))["encoder"]
P=D+"models/emotion-seed1"; tok=AutoTokenizer.from_pretrained(P); net=M.from_pretrained(P).cuda().eval()
@torch.no_grad()
def probs(d):
    o=sorted(range(len(d)),key=lambda i:len(d[i][0])); r=np.zeros((len(d),32),np.float32)
    for i in range(0,len(o),32):
        j=o[i:i+32]; r[j]=net(**tok([d[k][0] for k in j],return_tensors="pt",padding=True,truncation=True,max_length=128).to("cuda")).logits.softmax(-1).cpu().numpy()
    return r
keep=np.array([n in old for n in names]); idx=np.flatnonzero(keep); print(keep.sum(),"shared labels")
def rule(p,y,a,b):
    g=np.stack([p[:,G==k].sum(1) for k in range(8)],1); fine=p.max(1)>=a; group=~fine&(g.max(1)>=b)
    ok=np.where(fine,p.argmax(1)==y,g.argmax(1)==G[y]); said=fine|group; return round(float(said.mean()),3),round(float(ok[said].mean()),3),round(float(fine.mean()),3)
S={(s,u):(d,probs(d)) for s in("valid","test") for u,d in zip(("situation","message"),load(s))}
for u in("situation","message"):
    d,p=S["test",u]; y=np.array([k for _,k in d]); m=keep[y]; q=idx[p[m][:,idx].argmax(1)]
    print("NEW on the old model's test,",u,"n",m.sum(),"accuracy",round(acc(y[m],q),4),"F1",round(f1_score(y[m],q,average="macro"),4))
print("rule (sure enough for the exact feeling, sure enough for the group) -> share named, right when named, exact share")
for a in(.5,.6,.7):
    for b in(.5,.6,.7): print("  valid",a,b,*[rule(S["valid",u][1],np.array([k for _,k in S["valid",u][0]]),a,b) for u in("situation","message")])
print("  TEST .6 .6",*[rule(S["test",u][1],np.array([k for _,k in S["test",u][0]]),.6,.6) for u in("situation","message")])
def say(t):
    p=probs([(t,0)])[0]; g=np.array([p[G==k].sum() for k in range(8)]); i=p.argmax(); return f"{names[i]} {p[i]:.0%} / {gn[g.argmax()]} {g.max():.0%}"
for t in ["I feel stupid compared to everyone else","I feel anxious all the time and I cannot switch my mind off","I feel lonely","I cannot sleep at night","My chest feels tight","Work or study is too much for me","I am never good enough","I feel sad most days","Hello","It started a few days ago"]: print("  ",t,"->",say(t))
