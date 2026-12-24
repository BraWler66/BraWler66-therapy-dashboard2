import json,glob
from faster_whisper import WhisperModel
m=WhisperModel("D:/TherapyModels/whisper-small.en",device="cpu",compute_type="int8"); o={}
for k in [f"v{i}" for i in range(1,11)]+["user0"]:
    s,_=m.transcribe(k+".wav",language="en",word_timestamps=True)
    o[k]=[[w.word.strip(),round(w.start,2),round(w.end,2)] for x in s for w in x.words]; print(k,o[k])
json.dump(o,open("words.json","w"))
