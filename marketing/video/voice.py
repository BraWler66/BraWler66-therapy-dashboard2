import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
K = Kokoro("D:/TherapyModels/kokoro/kokoro-v1.0.onnx", "D:/TherapyModels/kokoro/voices-v1.0.bin")
L = dict(
 v1="Hey there. Meet Lumora: an AI you can talk to, that takes you somewhere calm.",
 v2="I'm Noor. Tell me what's on your mind.",
 v3="I listen. And once I understand, I take you there.",
 v4="Breathe with the sea, while the sun comes up.",
 v5="Rest your eyes on one star, under a whole galaxy.",
 v6="Or lay a heavy thought on a leaf, and let it go.",
 v7="Behind me is not one AI, but six, working together.",
 v8="Whisper hears you. Roberta names the feeling. Mistral finds the words. T5 finds what is underneath. And Kokoro gives me a voice.",
 v9="Then six questions become one score, so you can see how far you've come.",
 v10="Lumora. Light, from within.")
D = {}
for k, t in L.items():
    s, r = K.create(t, voice="af_heart", speed=0.98, lang="en-us")
    i = np.where(np.abs(s) > 0.01)[0]; s = s[max(0, i[0]-800):i[-1]+2400]
    sf.write(k + ".wav", s, r); D[k] = round(len(s) / r, 2)
for i in range(4): D[f"user{i}"] = round(sf.info(f"user{i}.wav").duration, 2)
# How open her mouth is, 30 times a second
s, r = sf.read("v2.wav"); n = r // 30
e = np.array([np.sqrt((s[i:i+n]**2).mean()) for i in range(0, len(s), n)]); np.savetxt("lips.txt", np.clip(e * 7, 0, 1), "%.3f")
json.dump(D, open("vo.json", "w")); print(D, sum(D[k] for k in L))
