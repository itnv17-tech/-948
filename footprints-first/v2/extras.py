"""썸네일과 영어 자막: python extras.py srt|thumb 출력폴더"""
import sys, os, numpy as np, cv2; from cut import *; from script import LINES
SP = os.environ.get("SP", "/tmp/claude-0/s/714883498024/scratchpad")
def srt(out, lang=1):
    import soundfile as sf; EN = {l[0]: l[lang] for l in LINES}; q = sorted((t, k) for k, t in NAR.items()); ts = lambda t: "%02d:%02d:%02d,%03d" % (int(t)//3600, int(t)//60 % 60, int(t) % 60, min(999, round(t % 1*1000)))
    with open(out, "w", encoding="utf-8") as f:
        for j, (t, k) in enumerate(q):
            k_ = "tp" if k == "tp2" else k; e = t+sf.info(f"{SP}/a2/voice/{k_}.wav").duration+.5; e = min(e, q[j+1][0]-.08) if j+1 < len(q) else e; f.write(f"{j+1}\n{ts(t)} --> {ts(e)}\n{EN[k_]}\n\n")
def thumb(out, shot="S18", i=6, x0=330, k=1.25):
    import comp, look, post; from PIL import Image, ImageDraw, ImageFont, ImageFilter
    L = dict(post.LOOK.get(shot, post.LOOK["*"])); L.update(grain=.006, expo=L["expo"]*k, vig=.25); g = look.grade(comp.Shot(shot).frame(i), **L); w = int(804*16/9); a = cv2.resize(g[:, x0:x0+w], (1280, 720), interpolation=cv2.INTER_AREA); im = Image.fromarray(a); F = lambda n, z: ImageFont.truetype(f"{SP}/fonts/{n}.ttf", z)
    sh = Image.new("L", im.size, 0); d = ImageDraw.Draw(sh); T = [((676, 372), "발자국이", 128), ((676, 512), "먼저 왔다", 128)]; [d.text(p, s, font=F("GowunBatang-Bold", z), fill=255, anchor="lm") for p, s, z in T]; im.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, int(v*1.4)))); d = ImageDraw.Draw(im); [d.text(p, s, font=F("GowunBatang-Bold", z), fill=(250, 246, 236), anchor="lm") for p, s, z in T]; d.text((682, 606), "THE FOOTPRINTS CAME FIRST", font=F("GowunBatang-Regular", 34), fill=(214, 208, 196), anchor="lm"); im.save(out)
if __name__ == "__main__":
    o = sys.argv[2]; os.makedirs(o, exist_ok=True); srt(o+"/subtitles_en.srt") if sys.argv[1] == "srt" else thumb(o+"/thumbnail.png", *(a if n == 0 else float(a) if "." in a else int(a) for n, a in enumerate(sys.argv[3:])))
