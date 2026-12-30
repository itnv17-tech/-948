"""영어 자막(SRT)과 썸네일. python extras.py <글꼴폴더> <tts> <출력폴더>"""
import sys, cv2, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from shots import table, FPS, frame
from script import LINES
fd, tts, out = sys.argv[1:4]; tb = table(); EN = {i: e for i, e, k in LINES}
q = sorted((f0/FPS+o, i) for fn, f0, k, n in tb[0] for i, o in n)
ts = lambda t: "%02d:%02d:%02d,%03d" % (t//3600, t//60 % 60, t % 60, round(t % 1*1000) % 1000)
with open(f"{out}/subtitles_en.srt", "w", encoding="utf-8") as f:
    for j, (t, i) in enumerate(q):
        e = t+sf.info(f"{tts}/{i}.wav").duration+.4
        if j+1 < len(q): e = min(e, q[j+1][0]-.04)
        f.write(f"{j+1}\n{ts(t)} --> {ts(e)}\n{EN[i]}\n\n")
T = {fn.__name__: (f0, k) for fn, f0, k, n in tb[0]}; f0, k = T["s40"]
a = frame(f0+int(k*.3), tb[0])
h, w = a.shape[:2]; cw = int(h*16/9); x = int((w-cw)*.35); a = cv2.resize(a[:, x:x+cw], (1280, 720), interpolation=cv2.INTER_CUBIC).astype(np.float32)
a *= (1-.45*np.clip((np.linspace(1, 0, 720)-.55)/.45, 0, 1))[:, None, None]; im = Image.fromarray(np.clip(a*1.12, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
d.text((50, 36), "발자국이\n먼저 왔다", font=ImageFont.truetype(f"{fd}/GowunBatang-Bold.ttf", 118), fill=(255, 246, 226), stroke_width=5, stroke_fill=(12, 20, 40), spacing=4)
im.save(f"{out}/thumbnail.png")
