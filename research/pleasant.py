# How sure must the reader be before it may call something pleasant? Chosen on validation data only.
import os,re,json,numpy as np,torch
from transformers import AutoTokenizer,AutoModelForSequenceClassification as M
D=os.environ.get("LUMORA_RESEARCH",".").rstrip("/")+"/"; exec(re.search(r"^GROUP=.*?(?=^tok=)",open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"train.py"),encoding="utf8").read(),re.M|re.S).group(0))
torch.set_num_threads(3); P=D+"models/emotion-seed1"; tok=AutoTokenizer.from_pretrained(P); net=M.from_pretrained(P).eval()
rng=np.random.default_rng(0)
def probs(d):
    r=np.zeros((len(d),32),np.float32); o=sorted(range(len(d)),key=lambda i:len(d[i][0]))
    with torch.inference_mode():
        for i in range(0,len(o),32):
            j=o[i:i+32]; r[j]=net(**tok([d[k][0] for k in j],return_tensors="pt",padding=True,truncation=True,max_length=128)).logits.softmax(-1).numpy()
    return r
pleasant=np.array([g in("positive",) for g in gn])
for split in("valid","test"):
    m=load(split)[1]; m=[m[i] for i in rng.choice(len(m),900,replace=False)]
    p=probs(m); y=np.array([k for _,k in m]); G8=np.stack([p[:,G==k].sum(1) for k in range(8)],1); pos=gn.index("positive")
    for t in(.6,.7,.8,.85,.9,.95):
        said=(G8.argmax(1)==pos)&(G8[:,pos]>=t); bad=said&(G[y]!=pos)
        print(split,"sure>=",t,"called pleasant",round(said.mean(),3),"wrongly",round(bad.sum()/max(said.sum(),1),3),"of unpleasant messages mislabelled",round(bad.sum()/(G[y]!=pos).sum(),3),flush=True)
