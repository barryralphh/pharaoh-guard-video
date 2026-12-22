import json, subprocess, glob, wave
import numpy as np
from scenes import LINES
FPS=24; SR=44100
d=json.load(open("audio/durations.json"))
d=[max(2,int(round(x*FPS)))/FPS for x in d]
T=sum(d); n=int(T*SR); t=np.arange(n)/SR
rng=np.random.default_rng(7)
starts=np.cumsum([0]+d[:-1])
# music: low drone, plucked desert-scale melody, war drum
mix=np.zeros(n)
for f,a in((73.42,.10),(73.9,.07),(110,.05),(146.8,.025)):
    mix+=a*np.sin(2*np.pi*f*t)*(0.75+0.25*np.sin(2*np.pi*0.07*t+f))
def add(at,sig):
    s=int(at*SR); e=min(n,s+len(sig))
    if e>s: mix[s:e]+=sig[:e-s]
def pluck(f):
    x=np.arange(int(1.4*SR))/SR
    return .07*np.exp(-x*3.2)*(np.sin(2*np.pi*f*x)+.4*np.sin(4*np.pi*f*x)+.15*np.sin(6*np.pi*f*x))
def drum(a=.32):
    x=np.arange(int(.7*SR))/SR
    return a*np.exp(-x*7)*np.sin(2*np.pi*(55*x+40*(1-np.exp(-x*18))/18))
scale=[293.7,311.1,370.0,392.0,440.0,466.2,554.4,587.3]  # D phrygian dominant
idx=0
for at in np.arange(1.0,T-1,0.9):
    idx=int(np.clip(idx+rng.integers(-2,3),0,7)); add(at,pluck(scale[idx]))
for at in np.arange(starts[4],starts[8],0.75):   # action part
    add(at,drum()); add(at+.375,drum(.14))
def boom():
    x=np.arange(int(2.2*SR))/SR
    return .5*np.exp(-x*2)*np.sin(2*np.pi*42*x)+.18*np.exp(-x*5)*rng.standard_normal(len(x))*np.exp(-x*3)
for i in(0,6,7,8): add(starts[i]+(d[i]*.6 if i==7 else 0),boom())
for s in starts[1:]:   # whoosh on cuts
    x=np.linspace(0,1,int(.5*SR))
    add(s-.25,.05*np.sin(np.pi*x)**2*np.convolve(rng.standard_normal(len(x)),np.ones(12)/12,"same")*3)
fade=np.minimum(1,np.minimum(t/1.5,(T-t)/2.0)); mix*=np.clip(fade,0,1)
mix=np.clip(mix,-1,1)
with wave.open("music.wav","wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes())
# captions
def ts(x): return f"{int(x//3600)}:{int(x%3600//60):02d}:{x%60:05.2f}"
ev=[]
for i,line in enumerate(LINES):
    words=line.split(); chunks=[" ".join(words[k:k+4]) for k in range(0,len(words),4)]
    total=sum(map(len,chunks)); at=starts[i]+.2; span=d[i]-.6
    for c in chunks:
        L=span*len(c)/total; ev.append(f"Dialogue: 0,{ts(at)},{ts(at+L)},C,,0,0,0,,{c}"); at+=L
open("subs.ass","w").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: C,DejaVu Sans,52,&H00FFFFFF,&H00000000,&H80000000,1,1,4,1,2,80,80,45
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""+"\n".join(ev)+"\n")
# concat frames scene by scene
files=[f for i in range(len(LINES)) for f in sorted(glob.glob(f"frames/s{i:02d}_*.jpg"))]
assert len(files)==sum(int(round(x*FPS)) for x in d), (len(files),T*FPS)
open("list.txt","w").write("".join(f"file '{f}'\nduration {1/FPS}\n" for f in files))
cmd=["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","list.txt","-i","music.wav"]
for i in range(len(LINES)): cmd+=["-i",f"audio/v{i:02d}.mp3"]
fc="".join(f"[{i+2}:a]aresample={SR},adelay={int((starts[i]+.2)*1000)}:all=1[v{i}];" for i in range(len(LINES)))
fc+="".join(f"[v{i}]" for i in range(len(LINES)))+f"amix=inputs={len(LINES)}:normalize=0,asplit[vo][key];"
fc+="[1:a][key]sidechaincompress=threshold=0.03:ratio=4:release=350[duck];[duck][vo]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5[a];"
fc+="[0:v]scale=1280:720:flags=lanczos,ass=subs.ass,format=yuv420p[v]"
cmd+=["-filter_complex",fc,"-map","[v]","-map","[a]","-r",str(FPS),"-c:v","libx264","-crf","19","-preset","medium","-c:a","aac","-b:a","192k","-t",str(T),"-movflags","+faststart","video.mp4"]
subprocess.run(cmd,check=True)
