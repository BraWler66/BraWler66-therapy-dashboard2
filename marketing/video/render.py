import json,sys,subprocess,threading,numpy as np,soundfile as sf,imageio_ffmpeg
from playwright.sync_api import sync_playwright
import os; TALL="TALL" in os.environ; PG=TALL and "page-tall.html" or "page.html"; PRE=TALL and "tall" or ""
FPS,T=30,56.5; FF=imageio_ffmpeg.get_ffmpeg_exe()
def page_html():
    s,r=sf.read("user0.wav"); n=r//30; e=[float(np.clip(np.sqrt((s[i:i+n]**2).mean())*5,0,1)) for i in range(0,len(s),n)]
    c=json.load(open("cuts.json")); d=json.load(open("session.json"))
    short=["The session overall","Your health now","Your state of mind","Handling challenges","What you feel","Anything missing"]
    a=[[q,x[1],f"{z['score']:g}"] for q,x,z in zip(short,d["answers"],d["result"]["detailed_scores"])]
    h=open(TALL and "film-tall.html" or "film.html",encoding="utf8").read()
    for k,v in dict(DISPLAY=sys.argv[1],BODY=sys.argv[2]).items(): h=h.replace(f"url({k})",f"url({v})")
    for k,v in dict(VOICE=c["voice"],WORDS=json.load(open("words.json")),ENVELOPE=e,PINGS=c["ping"],ANSWERS=a).items(): h=h.replace("="+k,"="+json.dumps(v),1)
    open(PG,"w",encoding="utf8").write(h)
def shoot(times,sink):
    with sync_playwright() as p:
        b=p.chromium.launch(args=["--allow-file-access-from-files","--use-angle=d3d11"]); g=b.new_page(viewport={"width":TALL and 1080 or 1920,"height":TALL and 1920 or 1080})
        g.on("pageerror",lambda e:print("ERR",e)); g.goto("file:///"+os.path.abspath(PG).replace("\\","/")); g.evaluate("document.fonts.ready.then(()=>Promise.all([document.fonts.load('600 90px Any'),document.fonts.load('500 30px Han')]))")
        for t in times: g.evaluate("t=>render(t)",t); sink(t,g.screenshot(type="jpeg",quality=96))
        b.close()
def part(i,times):
    f=subprocess.Popen([FF,"-y","-loglevel","error","-f","image2pipe","-c:v","mjpeg","-r",str(FPS),"-i","-","-c:v","libx264","-vf","scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p","-preset","veryfast","-crf","12","-color_range","tv",PRE+f"part{i}.mp4"],stdin=subprocess.PIPE)
    shoot(times,lambda t,j:f.stdin.write(j)); f.stdin.close(); f.wait()
page_html()
if sys.argv[3]=="stills":
    shoot([float(x) for x in sys.argv[4:]],lambda t,j:open(PRE+f"still{t:05.2f}.jpg","wb").write(j))
else:
    n=int(T*FPS); P=4; cut=[n*i//P for i in range(P+1)]
    th=[threading.Thread(target=part,args=(i,[k/FPS for k in range(cut[i],cut[i+1])])) for i in range(P)]; [x.start() for x in th]; [x.join() for x in th]
    open("parts.txt","w").write("".join(f"file {PRE}part{i}.mp4\n" for i in range(P)))
    subprocess.run([FF,"-y","-loglevel","error","-f","concat","-safe","0","-i","parts.txt","-i","audio.wav","-c:v","libx264","-preset","slow","-crf","17","-profile:v","high","-pix_fmt","yuv420p","-color_range","tv","-af","loudnorm=I=-14:TP=-1.2:LRA=9","-ar","48000","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-c:a","aac","-b:a","256k","-t",str(T),"-movflags","+faststart",sys.argv[4]],check=True)
