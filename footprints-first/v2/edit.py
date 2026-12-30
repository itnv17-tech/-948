"""합성과 편집
  python edit.py seg S18      샷 하나를 24fps 영상으로 합성 ($SP/r/seg/S18.mkv) + 프레임 사이 튐 검사
  python edit.py final 출력   이어 붙이기 + 제목, 한국어 자막, 디졸브, 크레딧 + 소리"""
import os, sys, json, subprocess, numpy as np, cv2
from cut import *; from script import LINES
SP = os.environ.get("SP", "/tmp/claude-0/s/714883498024/scratchpad"); SEG = f"{SP}/r/seg"; W, H = 1920, 804
sm = lambda a, b, t: (lambda x: x*x*(3-2*x))(min(1., max(0., (t-a)/(b-a))))
def torch(s, t):
    """손전등이 나가고 켜지는 순간 (S19 끝, S20 처음)"""
    if s == "S19": return .055 if t >= 8.02 else .10 if 7.35 <= t < 7.44 or 7.62 <= t < 7.70 or 7.78 <= t < 7.90 else 1.
    if s == "S20": return 0. if t < .94 else 1.25 if t < 1.02 else .55 if t < 1.07 else 1.
    return 1.
def seg(s):
    import comp, look, post; S = comp.Shot(s); N = FR[s]; assert S.N == N, (s, S.N, N); os.makedirs(SEG, exist_ok=True); f0 = int(round(T0[s]*FPS)); L = post.LOOK.get(s, post.LOOK["*"]); p = f"{SEG}/{s}"
    w = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-threads", "1", "-crf", "9", "-pix_fmt", "yuv444p", p+"_.mkv"], stdin=subprocess.PIPE); q = None; D = []; hl = []
    for i in range(N):
        comp.HEAL[0] = 0; im = S.frame(i); hl.append((comp.HEAL[0], i)); k = torch(s, i/FPS); im = im*k if k != 1 else im; g = look.grade(im, seed=f0+i, **L); w.stdin.write(g.tobytes()); a = cv2.GaussianBlur(cv2.resize(g, (240, 100), interpolation=cv2.INTER_AREA).astype(np.float32).mean(2), (0, 0), 2.); d = None if q is None else np.abs(a-q); D.append((0, 0) if d is None else (d.mean(), d.max())); q = a
        if i == 0: cv2.imwrite(p+"_first.png", g[..., ::-1])
    w.stdin.close(); assert w.wait() == 0; os.replace(p+"_.mkv", p+".mkv"); D = np.array(D); np.save(p+".npy", D); pop(s, D); print("   healed px, frame:", sorted(hl)[::-1][:4], flush=True)      # 어느 키프레임에서도 못 본 배경을 메운 화소 수 (많으면 키프레임을 더 넣을 것)
def pop(s, D):
    """이웃 프레임보다 갑자기 크게 바뀐 곳을 찾음"""
    o = []
    for i in range(1, len(D)):
        a = np.r_[D[max(1, i-4):i], D[i+1:i+5]]; m = np.median(a, 0) if len(a) else D[i]
        if D[i, 1] > 5 and D[i, 1] > 2.6*m[1]+1.5: o.append((i, round(float(D[i, 1]), 1), round(float(m[1]), 1)))
    print(s, "frames", len(D), "max", round(float(D[1:, 1].max()), 1) if len(D) > 1 else 0, "pops", o[:12], flush=True)
def final(out, wav=None, t0=0., t1=None):
    from PIL import Image, ImageDraw, ImageFont; fd = f"{SP}/fonts"; F_ = lambda n, z: ImageFont.truetype(f"{fd}/{n}.ttf", z); GB = lambda z: F_("GowunBatang-Bold", z); GR = lambda z: F_("GowunBatang-Regular", z); GA = lambda z: F_("GothicA1-Medium", z); KO = {i: k for i, e, k in LINES}; import soundfile as sf
    def text(items, h):
        im = Image.new("L", (1920, h), 0); d = ImageDraw.Draw(im)
        for s, f, y, *tr in items:
            if tr: wd = [f.getlength(c)+tr[0] for c in s]; x = 960-(sum(wd)-tr[0])/2; [d.text((x+sum(wd[:j]), y), c, font=f, fill=255, anchor="lm") for j, c in enumerate(s)]
            else: d.text((960, y), s, font=f, fill=255, anchor="mm")
        return np.asarray(im, np.float32)/255
    ev = []; q = sorted((t, k) for k, t in NAR.items()); CR = (244, 240, 230); INK = (10, 14, 22)
    for j, (t, k) in enumerate(q):
        k_ = "tp" if k == "tp2" else k; e = t+sf.info(f"{SP}/a2/voice/{k_}.wav").duration+.55; e = min(e, q[j+1][0]-.10) if j+1 < len(q) else e; f = GA(40); assert f.getlength(KO[k_]) < 1800; ev.append((t-.08, e, text([(KO[k_], f, 69)], 138), 942, .12, CR))
    a = T0["S04"]; ev.append((a+.9, a+6.15, text([("발자국이 먼저 왔다", GB(118), 130)], 260), 262, .9, INK)); ev.append((a+1.7, a+6.15, text([("THE FOOTPRINTS CAME FIRST", GR(36), 40, 9)], 90), 575, .9, INK))
    a = T0["S39"]; ev.append((a+1.0, a+8.1, text([("발자국이 먼저 왔다", GB(84), 70), ("The Footprints Came First", GR(34), 158)], 220), 330, 1., CR)); ev.append((a+1.9, a+8.1, text([("각본 · 연출 · 영상 · 음악    AI(Claude)가 코드로 직접 제작", GA(28), 26), ("렌더링  Blender Cycles      인물 기본형  MakeHuman      목소리  Kokoro TTS", GA(28), 78), ("악기 표본  Versilian Studios · Ivy Audio      현장음  FSD50K (CC0)", GA(28), 130)], 160), 590, 1., CR))
    t1 = t1 or DUR; dis = {"S33b": ("S34", .8), "S36c": ("S37", 1.)}; cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "24", "-i", "-"]+(["-ss", str(t0), "-i", wav] if wav else [])+["-c:v", "libx264", "-preset", "slow", "-crf", "19", "-aq-mode", "3", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv"]+(["-c:a", "aac", "-b:a", "256k", "-ar", "48000"] if wav else [])+["-shortest", "-movflags", "+faststart", out]; w = subprocess.Popen(cmd, stdin=subprocess.PIPE); n = 0
    for s, d, _ in CUT:
        f0 = int(round(T0[s]*FPS)); N = FR[s]
        if (f0+N)/FPS <= t0 or f0/FPS >= t1: continue
        r = None if s == "S39" else subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{SEG}/{s}.mkv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE); nx = cv2.imread(f"{SEG}/{dis[s][0]}_first.png")[..., ::-1].astype(np.float32) if s in dis else None
        for i in range(N):
            b = r.stdout.read(W*H*3) if r else None; t = (f0+i)/FPS
            if r: assert len(b) == W*H*3, (s, i)
            if t < t0 or t >= t1: continue
            F = np.zeros((1080, 1920, 3), np.uint8)
            if r: F[138:942] = np.frombuffer(b, np.uint8).reshape(H, W, 3)
            if nx is not None:
                x = sm(d-dis[s][1], d, i/FPS)
                if x > 0: F[138:942] = (F[138:942]*(1-x)+nx*x+.5).astype(np.uint8)
            for a, e, m, y, fa, c in ev:
                if a <= t <= e: al = (m*max(0, min(1, (t-a)/fa, (e-t)/fa)))[..., None]; z = F[y:y+m.shape[0]].astype(np.float32); F[y:y+m.shape[0]] = (z*(1-al)+np.array(c, np.float32)*al+.5).astype(np.uint8)
            w.stdin.write(F.tobytes()); n += 1
        if r: r.stdout.close(); r.wait()
    w.stdin.close(); print("frames", n, "of", int(round((t1-t0)*FPS)), "exit", w.wait())
if __name__ == "__main__":
    if sys.argv[1] == "seg": [seg(s) for s in sys.argv[2:]]
    else: final(sys.argv[2], *(sys.argv[3:4]), *map(float, sys.argv[4:6]))
