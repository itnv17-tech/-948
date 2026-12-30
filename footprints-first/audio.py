"""음악·효과음 합성과 내레이션 믹스. python audio.py <tts폴더> <출력.wav>"""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.ndimage import uniform_filter1d
from shots import table, FPS, STRIDE
SR = 44100; tb, NF = table(); D = NF/FPS; N = int(D*SR)+SR; rng = np.random.default_rng(1)
T0 = {fn.__name__: f/FPS for fn, f, k, n in tb}; LEN = {fn.__name__: k/FPS for fn, f, k, n in tb}
NAR = [(i, f/FPS+o) for fn, f, k, n in tb for i, o in n]; NT = dict(NAR)
mus, sfx, voc = (np.zeros((N, 2)) for _ in range(3))
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, "hp", fs=SR, output="sos"), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, "lp", fs=SR, output="sos"), x, axis=0)
    return x
def put(bus, t, x, g=1., pan=0.):
    i = int(t*SR)
    if x.ndim == 1: x = np.stack([x*np.cos((pan+1)*np.pi/4), x*np.sin((pan+1)*np.pi/4)], 1)*1.414
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), N-i)
    if n > 0: bus[i:i+n] += x[:n]*g
def env(n, a, r): e = np.ones(n); a = min(int(a*SR), n//2); r = min(int(r*SR), n-a); e[:a] = np.sin(np.linspace(0, np.pi/2, a))**2; e[n-r:] *= np.cos(np.linspace(0, np.pi/2, r))**2; return e
def hz(m): return 440*2**((m-69)/12)
IR = np.stack([rng.standard_normal(int(3.4*SR))*np.exp(-np.arange(int(3.4*SR))/SR*2.0) for _ in range(2)], 1); IR = filt(IR, 180, 5200); IR /= np.sqrt((IR**2).sum(0))
def rev(x, w=.35):
    if x.ndim == 1: x = np.stack([x, x], 1)
    y = np.stack([fftconvolve(x[:, c], IR[:, c]) for c in (0, 1)], 1); y[:len(x)] += 0; o = y*w; o[:len(x)] += x; return o
# ---- 악기
def box(m, d=2.6):      # 오르골
    t = np.arange(int(d*SR))/SR; f = hz(m); return sum(a*np.sin(2*np.pi*f*r*t)*np.exp(-t*k) for r, a, k in ((1, 1, 1.9), (2.0, .25, 3), (3.01, .22, 5), (5.4, .12, 9)))*np.minimum(1, t/.002)*.5
def piano(m, d=4.):
    t = np.arange(int(d*SR))/SR; f = hz(m); y = sum(np.sin(2*np.pi*f*h*np.sqrt(1+.0004*h*h)*t+h)*np.exp(-t*(.7+.32*h))/h**1.7 for h in range(1, 9)); return y*np.minimum(1, t/.006)*.45*env(len(t), .001, .6)
def pad(ms, d, a=2.5, r=3., br=900):
    t = np.arange(int(d*SR))/SR; o = np.zeros((len(t), 2))
    for m in ms:
        for q in range(4):
            f = hz(m)*(1+(q-1.5)*.0022); ph = rng.uniform(0, 6.3); vib = .6*np.sin(2*np.pi*(.17+.05*q)*t+ph); y = sum(np.sin(2*np.pi*f*h*t+ph*h+vib*h*.5)/h**1.35 for h in range(1, 7)); o[:, q % 2] += y
    return filt(o, 60, br)*env(len(t), a, r)[:, None]/len(ms)*.22
def boom(d=2.2, f=44):
    t = np.arange(int(d*SR))/SR; return np.sin(2*np.pi*(f*t+14*(1-np.exp(-t*16))/16*2))*np.exp(-t*2.6)*np.minimum(1, t/.004)
def noise(d): return rng.standard_normal(int(d*SR))
# ---- 자장가 (원곡, 3/4)
BEAT = .80
MEL = [(69, 1), (72, 1), (76, 1), (74, 2), (71, 1), (67, 1), (71, 1), (74, 1), (72, 3), (65, 1), (69, 1), (72, 1), (71, 2), (67, 1), (64, 1), (68, 1), (71, 1), (69, 3)]
BAS = [(45, 52, 57), (43, 50, 55), (43, 50, 59), (48, 55, 60), (41, 48, 57), (43, 50, 55), (40, 47, 56), (45, 52, 57)]
def lullaby(inst=box, bass=True, tr=0, beat=BEAT):
    o = np.zeros(int((24*beat+5)*SR)); t = 0
    for m, b in MEL:
        y = inst(m+tr); i = int(t*SR); o[i:i+len(y)] += y[:len(o)-i]; t += b*beat
    if bass:
        for k, ch in enumerate(BAS):
            for q, m in enumerate(ch): y = piano(m+tr); i = int((k*3+q)*beat*SR); o[i:i+len(y)] += y[:len(o)-i]*(.50 if q == 0 else .30)
    return o
FW = rev(lullaby(), .5); RV = rev(lullaby(bass=True, tr=-5, beat=.95)[::-1].copy(), .7)
def cutp(x, a, b, fa=1.5, fb=2.): y = x[int(a*SR):int(b*SR)].copy(); return y*env(len(y), fa, fb)[:, None]
# ---- 음악 배치
s = T0
put(mus, .5, pad((33, 45, 52, 57, 64), 13.5, 4, 4), .9); put(mus, 12, pad((29, 41, 53, 57, 60), 10.5, 3, 3), .8)
for k, m in enumerate((76, 74, 69)): put(mus, 3.2+k*3.3, rev(box(m), .7), .16)
put(mus, s["s03"], pad((40, 52, 59, 64), 19, 3, 4, 700), .7); put(mus, NT["b4"]+.6, boom(3), .5)
put(mus, s["s06"], pad((33, 45, 52, 57, 60, 64), 8, 1.2, 3.5, 1500), 1.3); put(mus, s["s06"]+.4, cutp(FW, 0, 5.8, .05, 2.5), .38)
put(mus, s["s07"], pad((33, 40, 45), 17, 3, 4, 500), 1.1); put(mus, s["s08"]-.5, cutp(RV, 3, 12.5, 3, 2.5), .34); put(mus, s["s08"], boom(3.5, 38), .8)
put(mus, s["s09"], pad((32, 44, 51), 24, 3, 4, 520), 1.1); put(mus, s["s09"]+.3, cutp(RV, 1, 22.5, 3, 3), .42)
put(mus, s["s12"], pad((33, 34, 45), 8, 2, 2, 480), 1.0)
run0, run1 = s["s13"]+.4, s["s18"]+.3; t = run0; k = 0
while t < run1-.2: put(mus, t, boom(.9, 52 if k % 4 else 42), .85 if k % 4 == 0 else .42); put(mus, t+.21, filt(noise(.05)*np.exp(-np.arange(int(.05*SR))/SR*70), 2500), .10, .3*(-1)**k); t += .42; k += 1
seq = (57, 60, 64, 60, 57, 60, 65, 60, 56, 59, 64, 59, 56, 59, 62, 59)
for k in range(int((run1-run0)/.21)): m = seq[(k//1) % 16]-12; tt = np.arange(int(.35*SR))/SR; put(mus, run0+k*.21, filt(sum(np.sin(2*np.pi*hz(m)*h*tt)/h for h in range(1, 9))*np.exp(-tt*11), 100, 1500), .15, .4*np.sin(k*.7))
put(mus, run0, pad((33, 45, 48, 52), run1-run0+1.5, 1, 2, 1100), 1.0); put(mus, s["s15"]+.9, boom(2.5, 36), .9)
put(mus, s["s18"], pad((29, 41, 48, 55, 60), 9, 1.5, 3, 1200), 1.0); put(mus, s["s19"]+1, pad((28, 40, 41, 47), 13, 2, 3, 700), 1.0); put(mus, s["s20"], cutp(RV, 9, 13, .6, 1.4), .45)
put(mus, s["s21"]+1, pad((33, 45, 52, 57), 11, 3, 3, 900), 1.0); put(mus, s["s22"], cutp(rev(lullaby(bass=False, beat=.95), .6), 0, 9.5, .4, 2.5), .30)
put(mus, s["s23"], pad((29, 41, 48, 57, 60), 13, 2, 4, 900), 1.0); put(mus, s["s25"]+.4, pad((36, 48, 55, 60, 64), 7.5, 2.5, 3, 1700), 1.1); put(mus, s["s25"]+.8, cutp(FW, 0, 8, .3, 3), .36)
put(mus, s["s26"], pad((40, 52, 59), 8, 2, 3, 700), .7)
put(mus, s["s27"], pad((33, 40, 45, 52), 17, 3, 3, 600), 1.0); put(mus, s["s28"]-1, cutp(RV, 0, 9.5, 3, 1.5), .42)
tn = s["s29"]+LEN["s29"]*.40                                     # 돌아서는 순간
put(mus, tn-2.2, (np.cumsum(filt(noise(2.4), 200, 2500))*0+filt(noise(2.4), 300, 3000))*np.linspace(0, 1, int(2.4*SR))**3, .10)
put(mus, tn, pad((33, 45, 52, 57, 60, 64, 69), 12, 1.2, 4, 2600), 1.7); put(mus, tn, boom(4, 40), .8); put(mus, tn+.6, rev(lullaby(), .5), .56)
put(mus, tn+10, pad((29, 41, 48, 57, 60, 65), 10, 3, 4, 1800), 1.2)
put(mus, s["s33"], pad((36, 43, 52, 55, 60, 64), 8, 2, 4, 1500), 1.1); put(mus, s["s34"]+3.2, pad((33, 40, 45), 7, 1.5, 3, 600), .9)
pt = s["s35"]+.2; put(mus, pt, rev(lullaby(piano, True, 0, .72), .4), .50); put(mus, pt, pad((33, 45, 52, 57), 6.5, 2, 2, 1100), .8); put(mus, pt+6, pad((29, 41, 53, 57, 60), 7, 2, 3, 1300), .9); put(mus, s["s37"]+1.8, pad((36, 48, 55, 60, 64, 67), 7, 1.5, 3, 2200), 1.1)
jt = s["s38"]; ch = [(33, 45, 52, 57, 60, 64), (31, 43, 50, 55, 59, 62), (36, 48, 55, 60, 64, 67), (29, 41, 48, 57, 60, 65), (31, 43, 50, 59, 62, 67)]
for k, c in enumerate(ch): put(mus, jt+k*4.4, pad(c, 7, 1.6, 2.6, 1500+250*k), 1.1+.08*k)
put(mus, jt+.5, rev(lullaby(lambda m: box(m, 4.)+.6*piano(m-12), True, 0, .90), .5), .46)
e0 = s["s41"]; put(mus, e0, pad((33, 45, 52, 57, 60, 64), 7, 1.5, 3, 2200), 1.4); put(mus, e0+5.6, pad((29, 41, 53, 57, 60, 69), 7, 1.5, 3, 2200), 1.3); put(mus, e0+.4, rev(lullaby(lambda m: box(m)+.5*box(m+12), True, 0, .84), .6), .58)
put(mus, s["s42"], pad((36, 48, 55, 60, 64, 72), 11.5, 2, 6, 1800), 1.2)
for k, m in enumerate((69, 72, 76, 81)): put(mus, s["s42"]+3+k*1.1, rev(box(m, 3.5), .8), .30)
# ---- 효과음
def wind(d, lo, hi, dep=.6, sp=.13):
    n = int(d*SR); o = np.zeros((n, 2)); t = np.arange(n)/SR
    for c in (0, 1): a = filt(rng.standard_normal(n), lo, hi); m = 1-dep+dep*(.5+.25*np.sin(2*np.pi*sp*t+c)+.25*np.sin(2*np.pi*sp*2.7*t+2*c+1)); o[:, c] = a*m
    return o
def windat(a, b, g, lo=120, hi=700, **k): x = wind(b-a+1.2, lo, hi, **k); put(sfx, a-.6, x*env(len(x), .7, .7)[:, None], g)
end = lambda n: s[n]+LEN[n]
windat(0, s["s07"], .075); windat(s["s07"], s["s09"], .035, 100, 400); windat(s["s09"], s["s12"], .08); windat(s["s12"], s["s13"], .03, 100, 400); windat(s["s13"], s["s23"], .10, 150, 900)
windat(s["s23"], end("s25"), .20, 200, 1500, dep=.75, sp=.21); windat(s["s26"], s["s27"], .05); windat(s["s27"], s["s32"], .07); windat(s["s32"], s["s34"], .06); windat(s["s34"], s["s35"], .05); windat(s["s35"], s["s37"], .018, 100, 400); windat(s["s37"], s["s39"], .06); windat(s["s39"], s["s41"], .17, 200, 1500, dep=.75, sp=.21); windat(s["s41"], e0+7, .10, 150, 900); windat(e0+7, D, .05)
def crunch(d=.24, b=1.):
    n = int(d*SR); t = np.arange(n)/SR; g = (rng.random(n) < .05)*rng.standard_normal(n)*3+rng.standard_normal(n)*.5; return filt(g, 350*b, 4200*b)*np.sin(np.pi*np.minimum(1, t/d)**.55)*.30
def heavy(): x = crunch(.55, .6); y = boom(.55, 58)*.8; x[:len(y)] += y[:len(x)]; return x
def steps(a, b, dt, g, f=crunch, pan=(0, 0), r=False):
    t = a; n = max(1, int((b-a)/dt)); k = 0
    while t < b-.05:
        x = f(); x = x[::-1] if r else x; u = (t-a)/(b-a); put(sfx, t, x*(.85+.3*rng.random()), g, pan[0]+(pan[1]-pan[0])*u+.12*(-1)**k); t += dt; k += 1
steps(s["s03"]+.3, s["s03"]+3.6, .62, .22, lambda: filt(boom(.18, 90), 60, 900)); steps(s["s04"]+.4, s["s04"]+2.0, .55, .55)
v = STRIDE/1.15; steps(s["s09"]+.3, end("s09"), v, .30, heavy, (0, 0), True); steps(s["s11"]+.3, end("s11"), v, .30, heavy, r=True); steps(s["s12"]+.6, end("s12"), 1.5, .20, heavy, r=True)
land, lift = s["s10"]+1.25, s["s10"]+1.25+STRIDE*1.28/1.05; put(sfx, land-.45, heavy()[::-1].copy(), .75); x = filt(noise(1.1), 900, 6000)*np.linspace(0, 1, int(1.1*SR))**3; put(sfx, lift-.95, x, .22); put(sfx, lift-.5, crunch(.6)[::-1].copy(), .8)
steps(s["s13"]+.5, end("s13"), .25, .55, pan=(.5, -.9))
for q, g in (("s14", .5), ("s15", .5), ("s16", .5), ("s17", .28), ("s18", .28)): steps(s[q], end(q) if q != "s15" else s[q]+1.6, .25, g)
for q in ("s14", "s16", "s17"): steps(s[q]+.4, end(q), 1.2, .28, heavy, r=True)
br = lambda: filt(noise(.42), 500, 2600)*np.sin(np.linspace(0, np.pi, int(.42*SR)))**2
for q in ("s14", "s15", "s16"):
    for k in range(int(LEN[q]/.62)): put(sfx, s[q]+.1+k*.62, br(), .07 if k % 2 else .045)
def ping(f0=1500, d=1.3):
    t = np.arange(int(d*SR))/SR; ph = 2*np.pi*np.cumsum(f0*np.exp(-t*7)+130)/SR; return np.sin(ph)*np.exp(-t*4.5)+filt(noise(d), 1500)*np.exp(-t*60)*.7
ck = s["s19"]+3.6
for k, (o, g, f) in enumerate(((-2.6, .16, 700), (-1.3, .12, 1000), (0, .85, 2400), (.11, .5, 3000), (.35, .4, 1800), (.8, .35, 2600), (1.5, .3, 1500), (2.3, .25, 2100), (4.2, .22, 1700), (6.3, .2, 2300), (8.4, .22, 1500), (11.0, .16, 2000), (14, .16, 1500))): put(sfx, ck+o, rev(ping(f, 1.6), .6), g, .6*np.sin(k*2.1))
put(sfx, ck, boom(1.6, 60), .7)
st22 = 1/(1.15/STRIDE); steps(s["s22"]+.9, end("s22"), st22, .6); steps(s["s23"]+.7, end("s23"), STRIDE/1.05, .5); steps(s["s24"], end("s24"), .73, .22); steps(s["s25"], end("s25"), .67, .22)
stp = s["s28"]+5.9; x = stp
for k in range(5): put(sfx, x-.3, heavy()[::-1].copy(), .62-.07*k, -.15-.17*k); x -= v
def creak(d=1.4, f=170): t = np.arange(int(d*SR))/SR; w = 1+.25*np.sin(2*np.pi*.9*t)+.05*np.sin(2*np.pi*7*t); ph = np.cumsum(f*w)/SR; return filt((np.mod(ph, 1)**6)*2-.3, 300, 2600)*env(len(t), .3, .5)
put(sfx, s["s13"]+.2, creak(.5, 300), .10); put(sfx, s["s29"]+1.9, rev(creak(3., 90), .4), .13); put(sfx, s["s31"]+.3, rev(creak(2.2, 75), .4), .09); put(sfx, s["s32"]+.6, rev(creak(2., 90)[::-1].copy(), .4), .08); put(sfx, e0+5.6, rev(creak(3.2, 80), .4), .08)
tt = np.arange(int(5*SR))/SR; hum = (np.sin(2*np.pi*110*tt)+.5*np.sin(2*np.pi*220.6*tt)+.3*np.sin(2*np.pi*331*tt))*env(len(tt), .6, 2); put(sfx, tn, hum, .035)
x = filt(noise(1.6), 500, 5000)*np.linspace(1, 0, int(1.6*SR))**2
steps(s["s32"]+3.4, end("s32"), STRIDE/1.25, .45, heavy, (-.1, -.9)); steps(s["s33"]+.2, end("s33"), STRIDE/1.35, .25, heavy)
of = s["s34"]+2.75; dn = np.arange(int(1.1*SR))/SR; pw = np.sin(2*np.pi*np.cumsum(60+260*np.exp(-dn*3))/SR)*np.exp(-dn*1.8); put(sfx, of, rev(pw, .4), .26); put(sfx, of-.02, filt(noise(.03), 1200), .3); on_ = s["s34"]+6.15; put(sfx, on_, rev(pw[::-1].copy(), .4), .26)
for k in range(6): put(sfx, s["s35"]+.5+k*1.1, rev(ping(3800+300*k, .3), .3), .05, .4); put(sfx, s["s36"]+.3+k*.6, rev(ping(3800+300*k, .3)[::-1].copy(), .3), .05, .4)
put(sfx, s["s37"]+LEN["s37"]*.38, rev(pw[::-1].copy(), .5), .26); steps(s["s38"]+.2, end("s38"), .42, .26, heavy); steps(s["s39"], end("s39"), .65, .22); steps(s["s39"]+.5, end("s39"), 2., .25, heavy, r=True); steps(s["s40"], end("s40"), .56, .2); steps(s["s40"]+.4, end("s40"), 1.9, .25, heavy, r=True)
steps(e0+.2, e0+5.3, STRIDE/1.3, .5, heavy)
# ---- 내레이션
ends = {}
for i, t in NAR:
    x, r_ = sf.read(f"{sys.argv[1]}/{i}.wav"); assert r_ == SR; x = filt(x, 75); x /= np.sqrt((x[np.abs(x) > .02]**2).mean())/.115; ends[i] = t+len(x)/SR; y = rev(x, .055); put(voc, t, y, 1.)
o = sorted(NAR, key=lambda a: a[1])
for (a, ta), (b, tb_) in zip(o, o[1:]):
    if ends[a] > tb_-.12: print("겹침", a, b, round(ends[a]-tb_, 2))
# 무전기: 첫 대사를 거꾸로
x, _ = sf.read(f"{sys.argv[1]}/h5.wav"); y, _ = sf.read(f"{sys.argv[1]}/g2.wav"); z = np.concatenate([y[::-1], np.zeros(9000), x[::-1]]); z = np.tanh(filt(z, 500, 2300)*5)*.5; put(sfx, s["s12"]+.1, z[:int(6.5*SR)], .16, .3)
x = filt(noise(6.8), 700, 4200)*(.6+.4*np.sin(np.arange(int(6.8*SR))/SR*5)**2)*env(int(6.8*SR), .1, .1); put(sfx, s["s12"], x, .045, .3)
# ---- 믹스
e = np.abs(voc).max(1); k = int(.35*SR); e = uniform_filter1d(np.minimum(1, e*9), k); duck = (1-.48*np.clip(e*1.5, 0, 1))[:, None]
mix = mus*.40*duck+sfx*.62*(1-.25*(1-duck)/.48)+voc*1.05; n = int(D*SR); mix = mix[:n]; mix[-int(1.2*SR):] *= np.linspace(1, 0, int(1.2*SR))[:, None]
r = lambda b: 20*np.log10(np.sqrt((b[:n]**2).mean())+1e-9); print("RMS mus %.1f sfx %.1f voc %.1f" % (r(mus*.40), r(sfx*.62), r(voc)), "peak", np.abs(mix).max())
mix = np.tanh(mix*1.0/max(1, np.abs(mix).max()/1.4)); sf.write(sys.argv[2], mix.astype(np.float32), SR, subtype="PCM_24"); print("done", D)
