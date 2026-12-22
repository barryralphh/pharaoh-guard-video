import asyncio, json, os, subprocess, edge_tts
from scenes import LINES
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
async def main():
    os.makedirs("audio",exist_ok=True); d=[]
    for i,t in enumerate(LINES):
        f=f"audio/v{i:02d}.mp3"
        for attempt in range(5):
            try:
                await edge_tts.Communicate(t,"en-US-ChristopherNeural",rate="-4%",pitch="-4Hz").save(f); break
            except Exception:
                if attempt==4: raise
                await asyncio.sleep(5)
        d.append(round(dur(f)+0.6,2))
    json.dump(d,open("audio/durations.json","w"))
    print(d,sum(d))
asyncio.run(main())
