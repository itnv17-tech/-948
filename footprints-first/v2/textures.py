"""손으로 그린 것들: 아이의 그림, 기록장, 시계판, 지도, 라디오 눈금"""
import os, math, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
SP = os.environ.get("SP", "/tmp/claude-0/s/714883498024/scratchpad"); T = f"{SP}/a2/tex"; FN = f"{SP}/fonts/"; os.makedirs(T, exist_ok=True); R = np.random.default_rng(7)
def nz(h, w, s, seed=0): x = gaussian_filter(np.random.default_rng(seed).standard_normal((h, w)), s, mode="wrap"); return x/x.std()
def paper(h, w, col, age=.5, seed=0):
    a = np.ones((h, w, 3))*np.array(col); a *= (1+.018*nz(h, w, 1.2, seed)+.03*nz(h, w, 40, seed+1))[..., None]; Y, X = np.mgrid[0:h, 0:w]; e = np.minimum(np.minimum(X, w-X), np.minimum(Y, h-Y))/min(h, w); st = np.clip(1-e/.16+.35*nz(h, w, 30, seed+2)*.5, 0, 1)**1.6*age; a *= 1-st[..., None]*np.array([.18, .30, .48]); return a
def ink(a, m, col): return a*(1-m[..., None])+np.array(col)*m[..., None]
def crayon(h, w, strokes, seed=0, soft=1.2):
    """strokes: [(점들, 굵기)] -> 크레용 자국 마스크"""
    S = 1; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    for P, r in strokes: d.line([tuple(p) for p in P], fill=255, width=max(1, int(r)), joint="curve"); [d.ellipse((p[0]-r/2, p[1]-r/2, p[0]+r/2, p[1]+r/2), fill=255) for p in P[::2]]
    m = gaussian_filter(np.asarray(im, float)/255, soft); g = nz(h, w, .9, seed)*.6+nz(h, w, 2.2, seed+1)*.6; return np.clip((m*1.75-.42-.34*np.clip(g+.1, -1, 2))*1.8, 0, 1)*.96
def wob(p, q, n=26, a=3., seed=None): r = R if seed is None else np.random.default_rng(seed); t = np.linspace(0, 1, n)[:, None]; P = np.array(p)+(np.array(q)-np.array(p))*t; w_ = gaussian_filter(r.standard_normal((n, 2)), (3, 0))*a*3; w_ -= w_[:1]*(1-t)+w_[-1:]*t; return P+w_
def scribble(poly, step, ang, r, a=2.):
    """다각형 안을 지그재그로 칠함"""
    from matplotlib.path import Path
    P = Path(poly); c = np.array(poly).mean(0); u = np.array([math.cos(ang), math.sin(ang)]); v = np.array([-u[1], u[0]]); L = 900; out = []; cur = []; fl = 1
    for k in np.arange(-L, L, step):
        t = np.linspace(-L, L, 700); q = c+v*k+u*t[:, None]; i = P.contains_points(q)
        if i.any(): j = np.nonzero(i)[0]; a_, b_ = q[j[0]], q[j[-1]]; seg = wob(a_+R.normal(0, a, 2), b_+R.normal(0, a, 2), 14, a*.5); cur.append(seg if fl > 0 else seg[::-1]); fl = -fl
    return [(np.concatenate(cur), r)] if cur else []
def drawing(head=True, out="drawing", fresh=False):
    h, w = 1500, 1080; a = paper(h, w, (.90, .885, .85), .06, 3) if fresh else paper(h, w, (.86, .82, .72), .9, 3); s = []; cx = 610; hd = (cx+4, 300, 112)
    t = np.linspace(0, 2*np.pi*1.08, 50); s.append((np.stack([hd[0]+hd[2]*np.cos(t)*(1+.03*np.sin(3*t)), hd[1]+hd[2]*1.04*np.sin(t)], 1), 15)); s.append((np.stack([hd[0]+2+hd[2]*.98*np.cos(t+.6), hd[1]+3+hd[2]*1.0*np.sin(t+.6)], 1), 9))
    s = s if head else []
    body = [(cx-46, 412), (cx+44, 410), (cx+98, 560), (cx+92, 900), (cx+60, 960), (cx-70, 960), (cx-96, 880), (cx-90, 560)]; s += scribble(body, 13, 1.35, 15, 5); s += scribble(body, 17, 1.75, 13, 5); s.append((wob(body[0], body[7], 20, 4), 14)); s.append((wob(body[1], body[2], 20, 4), 14))
    for x, y in ((-58, 0), (42, 4)): s.append((wob((cx+x, 950), (cx+x-10, 1290+y), 30, 6), 24)); s.append((wob((cx+x+8, 950), (cx+x+2, 1285+y), 30, 6), 20))
    for x in (-68, 42): [s.append((wob((cx+x-2, 1288), (cx+x-52+k*26, 1322+8*math.sin(k)), 8, 1.5), 9)) for k in range(5)]
    A = [(cx+84, 520), (cx+176, 700), (cx+190, 1010)]; s.append((np.concatenate([wob(A[0], A[1], 16, 5), wob(A[1], A[2], 18, 5)]), 19)); [s.append((wob(A[2], (A[2][0]-34+k*18, A[2][1]+120+10*math.sin(k*2)), 10, 2), 8)) for k in range(5)]
    B = [(cx-82, 520), (cx-190, 740), (cx-262, 985)]; s.append((np.concatenate([wob(B[0], B[1], 16, 5), wob(B[1], B[2], 18, 5)]), 19)); [s.append((wob(B[2], (B[2][0]-30+k*13, B[2][1]+84+8*math.sin(k*2)), 10, 2), 8)) for k in range(5)]
    kx = 292; s.append((np.stack([kx+37*np.cos(t), 1040+39*np.sin(t)], 1), 9)); kb = [(kx-26, 1084), (kx+26, 1084), (kx+62, 1212), (kx-62, 1212)]; s += scribble(kb, 12, .3, 9, 3); s += [(wob(kb[i], kb[(i+1) % 4], 12, 2), 9) for i in range(4)]; s += [(wob((kx-20, 1212), (kx-22, 1306), 10, 2), 10), (wob((kx+20, 1212), (kx+22, 1304), 10, 2), 10), (wob((kx+30, 1104), (kx+66, 1062), 10, 2), 9), (wob((kx-30, 1104), (kx-72, 1160), 10, 2), 9)]; s += [(np.array([(kx-13, 1034), (kx-12, 1037)]), 8), (np.array([(kx+13, 1034), (kx+14, 1037)]), 8), (np.stack([kx+15*np.cos(np.linspace(.4, 2.7, 9)), 1044+12*np.sin(np.linspace(.4, 2.7, 9))], 1), 5)]
    for tx, ty, th in ((110, 1180, 560), (948, 1210, 640), (1010, 1090, 420), (40, 1080, 380)): s.append((wob((tx, ty), (tx+R.normal(0, 8), ty-th), 24, 6), 12)); [s.append((wob((tx+R.normal(0, 4), ty-th*f), (tx+sd*th*.30*(1.08-f), ty-th*f+th*.13), 9, 3), 8)) for f in np.linspace(.2, .95, 8) for sd in (-1, 1)]
    s.append((np.concatenate([wob((20, 1322), (430, 1330), 30, 6), wob((430, 1330), (1060, 1318), 40, 6)]), 9)); m = crayon(h, w, s, 5); sm = np.clip(gaussian_filter(m, 26)*.35*(1+.5*nz(h, w, 9, 8)), 0, .22); a = ink(a, sm, (.25, .23, .22)); a = ink(a, m, (.045, .042, .045)); f = 1-.10*np.exp(-((np.arange(h)-h*.5)/4.)**2)[:, None]-.07*np.exp(-((np.arange(w)-w*.5)/4.)**2)[None]; a *= f[..., None]; save(a, out); save(m, out+"_mask"); return a
def save(a, n): Image.fromarray((np.clip(a, 0, 1)*255+.5).astype(np.uint8)).save(f"{T}/{n}.png")
def hand_text(size, items, font="ReenieBeanie.ttf", jit=1.5, seed=1):
    """연필 글씨: [(x, y, 글, 크기)] -> 마스크, 그리고 써 나가는 순서(0~1)"""
    w, h = size; im = np.zeros((h, w)); od = np.ones((h, w)); r = np.random.default_rng(seed); tot = sum(len(i[2]) for i in items); k = 0
    for x, y, s, sz in items:
        f = ImageFont.truetype(FN+font, sz); cx = x
        for ch in s:
            g = Image.new("L", (w, h), 0); ImageDraw.Draw(g).text((cx+r.normal(0, jit), y+r.normal(0, jit)), ch, font=f, fill=255); g = np.asarray(g, float)/255
            if ch != " ": xs = np.nonzero(g.max(0))[0]; m = g > .05; X = np.broadcast_to((np.arange(w)-xs[0])/max(1, xs[-1]-xs[0]), (h, w)); od[m] = np.minimum(od[m], ((k+X[m])/tot)); im = np.maximum(im, g)
            cx += f.getlength(ch)*1.02; k += 1
    return im*np.clip(.78+.16*nz(h, w, 1., 4), .3, 1), od
def ruled(w, h, seed, age=.35, col=(.84, .80, .70)):
    a = paper(h, w, col, age, seed)
    for y in range(150, h-60, 62): a[y:y+2] = a[y:y+2]*.6+np.array([.45, .55, .68])*.4
    a[:, 118:121] = a[:, 118:121]*.55+np.array([.72, .30, .28])*.45; return a
def foot_sketch(w, h, x0, y0, L, seed=3):
    """기록장 속 발자국 스케치 (연필선)"""
    import thing; r = .002; xs = np.arange(-.13, .13, r); ys = np.arange(-.31, .31, r); P = thing.foot_print(xs, ys, 1) > .35; from skimage.measure import find_contours; im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); k = L/.54*r
    for q in range(3):
        for c in find_contours(gaussian_filter(P.astype(float), 1.3), .5):
            if len(c) < 60: continue
            j = gaussian_filter(np.random.default_rng(seed+q).standard_normal(c.shape), (9, 0))*5; c = c+j; d.line([(x0+(b-len(xs)/2)*k, y0-(a-len(ys)/2)*k) for a, b in c], fill=200, width=3)
    m = np.asarray(im, float)/255; sh = np.asarray(Image.fromarray((P*255).astype(np.uint8)[::-1]).resize((int(len(xs)*k), int(len(ys)*k))), float)/255; H = np.zeros((h, w)); hh, ww = sh.shape; Y, X = np.mgrid[0:hh, 0:ww]; hat = (np.sin((X*.7+Y)*.42) > .25)*sh*.42; a, b = int(y0-hh/2), int(x0-ww/2); H[a:a+hh, b:b+ww] = hat; m = np.maximum(m, gaussian_filter(H, .8)); return m*np.clip(.8+.2*nz(h, w, 1., 9), .3, 1)
LOG_L = [(150, 96, "14:20   footprints - 40", 84), (150, 700, "54 cm", 104), (150, 800, "stride 1.70 m", 84), (150, 900, "5 toes. no shoe.", 84), (150, 1010, "none coming in", 84)]
LOG_R = [(150, 96, "21:00", 88), (420, 96, "36", 88), (150, 222, "21:05", 88), (420, 222, "35", 88), (150, 346, "21:10", 88), (420, 346, "34", 88)]
SUM = [(170, 560, "36 x 5 min", 112), (170, 700, "= 180 min", 112), (170, 850, "21:00 + 3 h", 112), (170, 1010, "= 24:00", 150)]
def logbook():
    w, h = 900, 1250; a = ruled(w, h, 11); m, _ = hand_text((w, h), LOG_L); m = np.maximum(m, foot_sketch(w, h, 610, 470, 480)); d = np.zeros((h, w)); d[230:712, 800:803] = .8; d[228:232, 786:818] = .8; d[710:714, 786:818] = .8; save(ink(a, np.maximum(m, d)*.86, (.10, .10, .12)), "log_l"); save(ink(ruled(w, h, 11, 1., (.76, .66, .47)), np.maximum(m, d)*.72, (.16, .12, .10)), "log_l_old")
    b = ruled(w, h, 12); save(b, "log_blank"); m1, o1 = hand_text((w, h), LOG_R, seed=2); m2, o2 = hand_text((w, h), SUM, seed=3); u = np.zeros((h, w)); u[1168:1173, 180:560] = .9; u[1182:1186, 190:545] = .8
    save(ink(b, m1*.86, (.10, .10, .12)), "log_r"); one = m1*(np.mgrid[0:h, 0:w][0] < 210); save(ink(b, one*.86, (.10, .10, .12)), "log_r1"); Yg, Xg = np.mgrid[0:h, 0:w]; five = m1*((Yg < 210) | ((Yg < 338) & (Xg < 400))); save(ink(b, five*.86, (.10, .10, .12)), "log_r5"); q = five*(Yg >= 210) > .1; np.save(f"{T}/log_r5.npy", np.array([Xg[q].min()/w, Xg[q].max()/w, 1-Yg[q].min()/h, 1-Yg[q].max()/h])); np.savez_compressed(f"{T}/log_sum.npz", base=ink(b, m1*.86, (.10, .10, .12)).astype(np.float32), m=np.maximum(m2, u).astype(np.float32), o=np.where(u > 0, .97, o2*.95).astype(np.float32)); save(ink(ink(b, m1*.86, (.10, .10, .12)), np.maximum(m2, u)*.9, (.09, .09, .11)), "log_sum")
def dial():
    s = 1400; a = np.ones((s, s, 3))*np.array([.80, .77, .68]); a *= (1+.02*nz(s, s, 60, 1)+.012*nz(s, s, 1.5, 2))[..., None]; im = Image.new("L", (s, s), 0); d = ImageDraw.Draw(im); c = s/2; f = ImageFont.truetype(FN+"Oswald.ttf", 128)
    for k in range(60): t = k*math.pi/30; r0, r1, w_ = (.86, .945, 15) if k % 5 == 0 else (.905, .945, 5); d.line([(c+c*r0*math.sin(t), c-c*r0*math.cos(t)), (c+c*r1*math.sin(t), c-c*r1*math.cos(t))], fill=255, width=w_)
    for k in range(1, 13): t = k*math.pi/6; d.text((c+c*.715*math.sin(t), c-c*.715*math.cos(t)), str(k), font=f, fill=255, anchor="mm")
    f2 = ImageFont.truetype(FN+"Oswald.ttf", 40); d.text((c, c+c*.30), "CLOUD PASS", font=f2, fill=190, anchor="mm"); save(ink(a, np.asarray(im, float)/255*.93, (.03, .03, .035)), "dial")
def topo():
    h, w = 900, 1200; z = nz(h, w, 90, 5)+.35*nz(h, w, 34, 6); z -= z.min(); z = z/z.max()*22; a = paper(h, w, (.78, .75, .64), .7, 8); g = np.hypot(*np.gradient(z)); fr = np.abs(z-np.round(z)); L = np.clip(1-fr/(g*1.1+1e-5), 0, 1)*.55; k5 = np.abs(np.round(z) % 5) < .1; L = np.where(k5, np.clip(1-fr/(g*1.9+1e-5), 0, 1)*.8, L); a *= (1-.22*np.clip(nz(h, w, 70, 9)+.3, 0, 1))[..., None]*np.array([.92, 1, .90])+.0; a = ink(a, L, (.36, .24, .15)); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); P = [(100, 760), (260, 640), (430, 650), (560, 500), (650, 430)]; [d.line([(P[i][0]+(P[i+1][0]-P[i][0])*t, P[i][1]+(P[i+1][1]-P[i][1])*t) for t in (q/7, (q+.6)/7)], fill=255, width=6) for i in range(4) for q in range(7)]; d.ellipse((636, 416, 664, 444), fill=255); save(ink(a, np.asarray(im, float)/255*.9, (.10, .08, .10)), "map")
def scale():
    w, h = 1200, 520; a = np.ones((h, w, 3))*np.array([.90, .62, .26]); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); f = ImageFont.truetype(FN+"Oswald.ttf", 54); f2 = ImageFont.truetype(FN+"Oswald.ttf", 38)
    for r_, (lo, hi, st) in enumerate(((2, 8, 1), (8, 20, 2), (20, 32, 2))):
        y = 110+r_*150; d.line([(60, y), (w-60, y)], fill=230, width=4)
        for k in range(61): x = 60+(w-120)*k/60; d.line([(x, y), (x, y-(34 if k % 10 == 0 else 18))], fill=230, width=5 if k % 10 == 0 else 3)
        for k in range(7): x = 60+(w-120)*k/6; d.text((x, y+34), str(round(lo+(hi-lo)*k/6)), font=f, fill=235, anchor="mm")
    save(ink(a, np.asarray(im, float)/255*.95, (.03, .02, .01)), "scale")
if __name__ == "__main__": drawing(); logbook(); dial(); topo(); scale(); print("ok")
