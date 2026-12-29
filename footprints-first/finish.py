"""조각 합치기 + 제목/자막/크레딧 + 소리. python finish.py <seg> <mix.wav> <글꼴폴더> <tts> <out.mp4>"""
import os, sys, glob, subprocess, numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from shots import table, FPS
from script import LINES
seg, wav, fd, tts, out = map(os.path.abspath, sys.argv[1:6]); tb, NF = table(); KO = {i: k for i, e, k in LINES}; T0 = {f.__name__: a/FPS for f, a, k, n in tb}; LEN = {f.__name__: k/FPS for f, a, k, n in tb}
B = lambda n: ImageFont.truetype(f"{fd}/GowunBatang-Bold.ttf", n); R = lambda n: ImageFont.truetype(f"{fd}/GowunBatang-Regular.ttf", n); G = ImageFont.truetype(f"{fd}/GothicA1-Medium.ttf", 40)
def text(items, h, sp=0):
    im = Image.new("L", (1920, h), 0); d = ImageDraw.Draw(im)
    for s, f, y in items: d.text((960, y), s, font=f, fill=255, anchor="mm")
    return np.asarray(im, np.float32)/255
ev = []; q = sorted((f0/FPS+o, i) for fn, f0, k, n in tb for i, o in n)
for j, (t, i) in enumerate(q):
    e = t+sf.info(f"{tts}/{i}.wav").duration+.55
    if j+1 < len(q): e = min(e, q[j+1][0]-.04)
    f = ImageFont.truetype(f"{fd}/GothicA1-Medium.ttf", 40); assert f.getlength(KO[i]) < 1800; ev.append((t-.08, e, text([(KO[i], f, 69)], 138), 942, .12))
a = T0["s06"]; ev.append((a+.9, a+LEN["s06"]-.5, text([("발자국이 먼저 왔다", B(112), 90), ("THE  FOOTPRINTS  CAME  FIRST", R(34), 196)], 250), 270, .9))
a = T0["s42"]; ev.append((a+2.4, a+LEN["s42"]-1.2, text([("발자국이 먼저 왔다", B(84), 70), ("오리지널 단편 애니메이션", R(34), 156), ("그림 · 음악 · 효과음  직접 제작한 코드      목소리  Supertonic TTS", R(28), 214)], 250), 250, 1.))
segs = sorted(glob.glob(seg+"/[0-9][0-9][0-9][0-9][0-9].mkv")); open(seg+"/l.txt", "w").write("".join(f"file '{s}'\n" for s in segs))
r = subprocess.Popen(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", seg+"/l.txt", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
w = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "-", "-i", wav, "-af", "loudnorm=I=-16:TP=-1.5:LRA=13", "-ar", "48000", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
n = 0; F = np.zeros((1080, 1920, 3), np.uint8)
while True:
    b = r.stdout.read(1920*804*3)
    if len(b) < 1920*804*3: break
    F[138:942] = np.frombuffer(b, np.uint8).reshape(804, 1920, 3); F[942:] = 0; t = n/FPS
    for s, e, m, y, fa in ev:
        if s <= t <= e:
            al = (m*max(0, min(1, (t-s)/fa, (e-t)/fa)))[..., None]; z = F[y:y+m.shape[0]].astype(np.float32); F[y:y+m.shape[0]] = (z*(1-al)+np.array([244, 240, 230])*al).astype(np.uint8)
    w.stdin.write(F.tobytes()); n += 1
w.stdin.close(); print("frames", n, "of", NF, "exit", w.wait())
