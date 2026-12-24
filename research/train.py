# Trains the new emotion model. Groups were fixed before any result was seen; the test split is read once, at the end.
import os,json,sys,time,random,numpy as np,torch
from torch.utils.data import DataLoader
from sklearn.metrics import accuracy_score as acc,f1_score,confusion_matrix
from transformers import AutoTokenizer,AutoModelForSequenceClassification as M,get_linear_schedule_with_warmup as sched
seed=int(sys.argv[1]); random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"; OUT=D+f"models/emotion-seed{seed}"; BASE="FacebookAI/roberta-base"
GROUP={k:g for g,v in {"anxiety":"afraid terrified anxious apprehensive","sadness":"sad devastated disappointed","loneliness":"lonely","anger":"angry annoyed furious disgusted jealous","shame":"ashamed embarrassed guilty","nostalgia":"nostalgic sentimental","surprise":"surprised","positive":"joyful excited content grateful proud impressed hopeful confident prepared anticipating trusting faithful caring"}.items() for k in v.split()}
names=sorted(GROUP); enc={n:i for i,n in enumerate(names)}; assert len(names)==32
gn=sorted(set(GROUP.values())); G=np.array([gn.index(GROUP[n]) for n in names])
def load(s):
    sit,msg={},{}
    for l in open(D+f"data/ed/empatheticdialogues/{s}.csv",encoding="utf8").readlines()[1:]:
        r=l.rstrip("\n").split(","); c=lambda t:t.replace("_comma_",",").strip()
        sit.setdefault(r[0],(c(r[3]),enc[r[2]]))
        if r[1]=="1": msg[r[0]]=(c(r[5]),enc[r[2]])
    return list(sit.values()),list(msg.values())
tok=AutoTokenizer.from_pretrained(BASE); net=M.from_pretrained(BASE,num_labels=32,id2label=dict(enumerate(names)),label2id=enc).cuda()
def col(b): 
    e=tok([t for t,_ in b],return_tensors="pt",padding=True,truncation=True,max_length=128); e["labels"]=torch.tensor([y for _,y in b]); return e
@torch.no_grad()
def probs(d):
    net.eval(); o=sorted(range(len(d)),key=lambda i:len(d[i][0])); P=np.zeros((len(d),32),np.float32)
    for i in range(0,len(o),64):
        j=o[i:i+64]; e=col([d[k] for k in j]).to("cuda"); e.pop("labels"); P[j]=net(**e).logits.softmax(-1).cpu().numpy()
    return P
def measure(d):
    P=probs(d); y=np.array([v for _,v in d]); a=P.argmax(1); Q=np.stack([P[:,G==g].sum(1) for g in range(len(gn))],1); gy,ga=G[y],Q.argmax(1)
    r=dict(n=len(d),acc32=acc(y,a),f1_32=f1_score(y,a,average="macro"),top3=float(np.mean([t in q for t,q in zip(y,np.argsort(-P,1)[:,:3])])),acc8=acc(gy,ga),f1_8=f1_score(gy,ga,average="macro"),majority8=float(np.bincount(gy).max()/len(gy)))
    c=Q.max(1); r["confident8"]={str(t):[round(float((c>=t).mean()),3),round(acc(gy[c>=t],ga[c>=t]),3)] for t in(.5,.7,.9)}
    return r,confusion_matrix(gy,ga).tolist()
sit,msg=load("train"); tr=sit+msg; vs,vm=load("valid"); print("train",len(tr),"valid",len(vs),len(vm),flush=True)
E,BS=3,32; dl=DataLoader(tr,BS,shuffle=True,collate_fn=col); steps=E*len(dl)
op=torch.optim.AdamW(net.parameters(),lr=2e-5,weight_decay=.01); sc=sched(op,steps//10,steps); best=0; t0=time.time()
for e in range(E):
    net.train()
    for i,b in enumerate(dl):
        loss=torch.nn.functional.cross_entropy(net(input_ids=b["input_ids"].cuda(),attention_mask=b["attention_mask"].cuda()).logits,b["labels"].cuda(),label_smoothing=.1)
        loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(),1.); op.step(); sc.step(); op.zero_grad()
        if i==50 and e==0: print("estimated minutes",round((time.time()-t0)/51*steps/60,1),flush=True)
    r,_=measure(vs+vm); print("epoch",e+1,"loss",round(loss.item(),3),{k:v if isinstance(v,dict) else round(float(v),4) for k,v in r.items()},flush=True)
    if r["f1_32"]>best: best=r["f1_32"]; net.save_pretrained(OUT); tok.save_pretrained(OUT)
net=M.from_pretrained(OUT).cuda(); ts,tm=load("test"); out={"seed":seed,"groups":gn}
for n,d in(("situation",ts),("message",tm)):
    out[n],cm=measure(d); out[n]["confusion8"]=cm; print("TEST",n,{k:v for k,v in out[n].items() if k!="confusion8"},flush=True)
json.dump(out,open(D+f"emotion-seed{seed}.json","w"),indent=1,default=float)
