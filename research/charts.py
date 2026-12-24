# Draws the charts in RESULTS.md from tables.json.
import json,os,numpy as np,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
H=os.path.dirname(os.path.abspath(__file__)); O=os.path.join(H,"figures"); os.makedirs(O,exist_ok=True)
T=json.load(open(os.path.join(H,"tables.json"))); E=json.load(open(os.path.join(H,"emotion-seed1.json")))
INK,SOFT,GRID,BLUE,GREY="#191919","#666666","#e6e6e6","#257de0","#b4b4b4"
plt.rcParams.update({"font.family":["Segoe UI","DejaVu Sans"],"font.size":11,"text.color":INK,"axes.labelcolor":SOFT,"xtick.color":SOFT,"ytick.color":INK,"axes.edgecolor":GRID,"svg.fonttype":"none"})
def save(f,n): f.savefig(os.path.join(O,n+".png"),dpi=200,facecolor="white",bbox_inches="tight"); plt.close(f)
def title(ax,a,b): ax.set_title(a,loc="left",fontsize=13,fontweight="bold",pad=26); ax.text(0,1.02,b,transform=ax.transAxes,color=SOFT,fontsize=10,va="bottom")
# 1. Three methods on the same conversations
R=T["situation"]["shared25"]; rows=[("Lumora's RoBERTa","roberta",BLUE),("Word counting","words",GREY),("Earlier BERT","bert",GREY)]
f,ax=plt.subplots(figsize=(7.4,2.5))
for i,(n,k,c) in enumerate(rows):
    m,a,b=[100*v for v in R[k]["acc"]]; ax.barh(-i,m,.46,color=c); ax.plot([a,b],[-i,-i],color=INK,lw=1.4,solid_capstyle="butt"); ax.text(b+1.5,-i,f"{m:.1f}%",va="center",fontweight="bold")
ax.set_yticks([0,-1,-2],[r[0] for r in rows]); ax.set_xlim(0,100); ax.set_xticks(range(0,101,25),[f"{v}%" for v in range(0,101,25)]); ax.grid(axis="x",color=GRID,lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
[s.set_visible(False) for s in ax.spines.values()]; title(ax,"Naming the right feeling out of 25",f"{R['n']:,} unseen conversations. Black lines show 95% intervals."); save(f,"comparison")
# 2. Which groups get mixed up
C=np.array(E["situation"]["confusion8"],float); P=100*C/C.sum(1,keepdims=True); g=[x.capitalize() for x in E["groups"]]
f,ax=plt.subplots(figsize=(7.4,6)); ax.imshow(P,cmap=LinearSegmentedColormap.from_list("b",["#f7fafe","#9cc4f3",BLUE,"#123f75"]),vmin=0,vmax=100)
for i in range(8):
    for j in range(8):
        if P[i,j]>=.5: ax.text(j,i,f"{P[i,j]:.0f}",ha="center",va="center",color="white" if P[i,j]>45 else INK,fontsize=10)
ax.set_xticks(range(8),g,rotation=35,ha="right",color=INK); ax.set_yticks(range(8),[f"{n} ({int(s):,})" for n,s in zip(g,C.sum(1))]); ax.set_xlabel("Named by the model"); ax.set_ylabel("True group (conversations)"); ax.tick_params(length=0)
ax.set_xticks(np.arange(-.5,8),minor=True); ax.set_yticks(np.arange(-.5,8),minor=True); ax.grid(which="minor",color="white",lw=2); ax.tick_params(which="minor",length=0); [s.set_visible(False) for s in ax.spines.values()]
title(ax,"Which groups get mixed up","Percent of each true group. Described situations, 2,547 conversations."); save(f,"confusion")
# 3. Strong and weak feelings
F=sorted(((k,v["f1"]) for k,v in T["situation"]["per_feeling"].items()),key=lambda x:x[1]); f,ax=plt.subplots(figsize=(7.4,8.2))
y=np.arange(32); v=[100*b for _,b in F]; ax.hlines(y,0,v,color=GRID,lw=1.2); ax.scatter(v,y,s=60,color=BLUE,zorder=3)
for i in (0,1,2,29,30,31): ax.text(v[i]+2,i,f"{v[i]:.0f}",va="center",fontsize=10)
ax.set_yticks(y,[k.capitalize() for k,_ in F]); ax.set_xlim(0,100); ax.set_ylim(-.8,31.8); ax.set_xlabel("F1 score (100 is perfect)"); ax.tick_params(length=0); [s.set_visible(False) for s in ax.spines.values()]
title(ax,"Some feelings are much easier than others","F1 score for each of the 32 feelings. Described situations."); save(f,"feelings")
