"""현장음과 효과음 (FSD50K의 CC0 녹음 + 합성), 내레이션, 최종 믹스.
규칙: 그것의 걸음은 언제나 '거꾸로 틀어 놓은 눈 밟는 소리'다. 발을 뗀 자리의 눈이 도로 아무는 소리.
마지막 눈보라 장면에서만 같은 소리가 바로 들린다."""
from snd import *
from cut import *
import os, sys
am, rm, ex, cl, vo, vr = (Bus(DUR) for _ in range(6))                            # 배경음, 실내, 바깥, 가까운 소리, 내레이션, 기계 속 목소리
def W(i): return f"{SP}/sfx/wav/{i}.wav"
def mono(x): return x.mean(1) if x.ndim == 2 else x
def clip(i, a=0., b=None, g=.2, lo=None, hi=None, r=1., fi=.004, fo=.05, m=True):
    """녹음의 [a, b]초를 잘라 최대값 g로"""
    x = load(W(i))[n_(a):n_(b) if b else None]; x = mono(x) if m else x; x = rs(x, r) if r != 1 else x; x = filt(x, lo, hi) if lo or hi else x; return pk(fade(x, fi, fo), g)
def amb(i, d, a=0., b=None, g=.03, lo=None, hi=None, seed=0, r=1., xf=1.2, fi=.6, fo=.6):
    """배경음을 이어 붙여 d초로. g: 평균 세기"""
    x = load(W(i))[n_(a):n_(b) if b else None]; x = rs(x, r) if r != 1 else x; X = min(n_(xf), len(x)//3); n = n_(d); o = np.zeros((n+len(x)+X, 2)); i = 0; w = np.sqrt(np.linspace(0, 1, X))[:, None]; q = x.copy(); q[:X] *= w; q[-X:] *= w[::-1]
    k0 = int(rng.integers(0, max(1, len(q)-X))); L_ = n+k0; o = np.zeros((L_+len(x)+X, 2))                # 볼 때마다 다른 자리에서 시작 (같은 소리가 반복되지 않게)
    while i < L_: o[i:i+len(q)] += q; i += len(q)-X
    o = o[k0:k0+n]; o = filt(o, lo, hi) if lo or hi else o; return fade(o*(g/rms(o)), fi, fo)
def span(bus, s0, a, s1, b, fn, **k): t0 = at(s0, a); t1 = at(s1, b); bus.put(t0, fn(t1-t0), **k)
# ---------------- 발소리
STEP = [("382275", .61, 1.02), ("382275", 2.41, 2.76), ("382275", 3.65, 3.91), ("382275", 4.28, 4.72), ("382275", 5.42, 5.94), ("382275", 6.68, 7.16), ("382275", 7.33, 7.83), ("382275", 8.53, 8.96)]
DEEP = [("94322", 2.96, 3.29), ("94322", 3.59, 4.03), ("94322", 4.22, 4.65), ("94322", 5.77, 6.04), ("94322", .26, .55)]
def crunch(k=0, g=.2, hi=None): i, a, b = STEP[k % len(STEP)]; return clip(i, a-.02, b+.05, g, 120, hi, r=1+.06*((k*7) % 5-2)/2)
def big(k=0, g=.3, rev=True, hi=None, low=1.):
    """그것의 한 걸음: 잘게 바스러지는 소리가 거꾸로 자라다가, 뚝 멎는다"""
    i, a, b = DEEP[k % len(DEEP)]; x = clip(i, a-.03, b+.12, .5, 70, 6000, r=.60, fo=.12); j, c, e = STEP[(k*3+1) % len(STEP)]; y = clip(j, c-.02, e+.10, .34, 500, 9000, r=.80, fo=.12); n = max(len(x), len(y)); o = np.zeros(n); o[:len(x)] += x; o[:len(y)] += y
    t = np.arange(n)/SR; o += low*.34*np.sin(2*np.pi*(46*t+2.2*(1-np.exp(-t*30))))*np.exp(-t*9)*np.minimum(1, t/.004); o = fade(o, .002, .1); o = reverse(o) if rev else o; o = filt(o, None, hi) if hi else o; return pk(o, g)
def footfall(bus, t, k=0, g=.3, p=0., hi=None, low=1., rev=True):
    """t: 발이 놓이는 순간. 거꾸로일 때는 그 직전까지 소리가 자란다"""
    x = big(k, g, rev, hi, low); bus.put(t-len(x)/SR+.02 if rev else t-.01, x, 1., p)
def steps(bus, ts, g=.12, p=0., k0=0, hi=None, alt=.12): [bus.put(t, crunch(k0+i, g*(1+.18*rng.normal()), hi), 1., p+(alt if i % 2 else -alt)) for i, t in enumerate(ts)]
def boards(bus, ts, g=.10, p=0.): S = [("265754", 1.07, 1.47), ("265754", 3.22, 3.5), ("265754", 4.22, 4.62), ("265754", 6.34, 6.7), ("164494", 1.37, 1.51)]; [bus.put(t, clip(S[i % 5][0], S[i % 5][1]-.02, S[i % 5][2]+.05, g*(1+.2*rng.normal()), 60, 5200), 1., p) for i, t in enumerate(ts)]
# ---------------- 숨
BR = {"out": ("434548", .39, 1.31), "out2": ("434548", 2.29, 2.73), "in": ("434548", 1.52, 1.88), "in2": ("434548", 3.06, 3.51), "long": ("434548", 6.99, 8.61), "sharp": ("434548", 4.21, 5.05), "pair": ("434548", 2.29, 3.55), "run": ("434548", .39, 3.55), "mid": ("434548", 6.16, 6.82)}
def breath(bus, s, t, k="out", g=.045, p=0., r=1.04, hi=7000): i, a, b = BR[k]; bus.put(at(s, t), clip(i, a-.03, b+.08, g*1.5, 160, hi, r=r, fi=.03, fo=.10), 1., p)
# ---------------- 배경
def soft(x, c): return np.tanh(x/c)*c
def room_(s0, a, s1, b, k=1., stove=1., wind=1., fi=.05, fo=.05):
    d = at(s1, b)-at(s0, a); x = st(filt(rng.standard_normal(n_(d)), 40, 190, 2))*.012*k; x += amb("182899", d, g=.0065*wind*k, lo=60, hi=900, fi=.01, fo=.01)*lfo(n_(d), .12, int(a*10)+3, .4, 1.4)[:, None]
    if stove: x += soft(amb("410404", d, g=.012*stove, lo=150, hi=8000, fi=.01, fo=.01), .045*stove); x += st(filt(rng.standard_normal(n_(d)), 60, 260, 2))*.007*stove*lfo(n_(d), 3., 5, .5, 1.2)[:, None]
    am.put(at(s0, a), fade(x, fi, fo))
def out_(s0, a, s1, b, k=1., i="407014", hi=2600, lo=90, fi=.05, fo=.05, whistle=0.):
    d = at(s1, b)-at(s0, a); x = amb(i, d, g=.020*k, lo=lo, hi=hi, fi=.01, fo=.01)*lfo(n_(d), .2, int(k*10)+int(a*3), .5, 1.35)[:, None]
    if whistle: x += amb("422864", d, g=.012*whistle, lo=300, hi=3800, fi=.01, fo=.01)*lfo(n_(d), .16, 8, .1, 1.3)[:, None]
    am.put(at(s0, a), fade(x, fi, fo))
TK = [("408741", .44, .60), ("408741", 1.45, 1.60)]
def ticks(s0, a, s1, b, g=.02, bus=None, hi=6500, lo=200, p=.1, g1=None):
    t0, t1 = at(s0, a), at(s1, b); t = TICK+np.ceil(t0-TICK-1e-6); i = int(round(t-TICK))
    while t < t1-1e-6: q = (t-t0)/max(t1-t0, 1e-6); i_, c, d = TK[i % 2]; (bus or rm).put(t, clip(i_, c-.005, d, (g if g1 is None else g+(g1-g)*q)*(1.8 if g < .1 else 1.), lo, hi, r=1. if i % 2 else 1.03), 1., p); t += 1.; i += 1
# ---------------- 기계 속 목소리
def voice(k):
    x, sr = sf.read(f"{SP}/a2/voice/{k}.wav", dtype="float32"); return resample_poly(x, 147, 80)
def shift(x, f): from scipy.signal import hilbert; return np.real(hilbert(x)*np.exp(2j*np.pi*f*np.arange(len(x))/SR))
def radio(x, det=0., lo=330, hi=3100, drive=4., seed=0):
    y = shift(x, det) if det else x; y = filt(y, lo, hi, 3); y = np.tanh(y/np.abs(y).max()*drive)/1.2; y = filt(y, lo*.9, hi*1.05, 2); return norm(y*lfo(len(y), 1.6, seed, .45, 1.15), .1)
def static(d, g=.02, seed=0):
    n = n_(d); r = np.random.default_rng(seed); x = filt(r.standard_normal(n), 420, 3400, 2)*(.55+.45*lfo(n, 2.2, seed, 0, 1)); c = np.zeros(n); k = r.integers(0, n, int(d*16)); c[k] = r.standard_normal(len(k))*r.random(len(k))**2*22; x = x+filt(c, 300, 5200); t = np.arange(n)/SR; w = 820+260*np.sin(2*np.pi*.11*t+seed)+90*np.sin(2*np.pi*.43*t); x = x+.16*np.sin(2*np.pi*np.cumsum(w)/SR)*lfo(n, .5, seed+3, 0, 1)**2; return soft(norm(x, .1)*(g/.1), g*4.5)
def tape(d, g=.010, hum=1.): n = n_(d); t = np.arange(n)/SR; return st(filt(rng.standard_normal(n), 900, 9000)*g*.8+hum*g*(.5*np.sin(2*np.pi*100*t)+.25*np.sin(2*np.pi*300*t+1)+.12*np.sin(2*np.pi*50*t))*(1+.1*np.sin(2*np.pi*4.2*t)))
def key(bus, t, g=.25, p=0.): bus.put(t, clip("409094", 0, .35, g*.8, 90), 1., p); bus.put(t+.004, clip("404845", 0, .4, g*.6, 60, 5000, r=.8), 1., p); tt = T(.12); bus.put(t, np.sin(2*np.pi*(78*tt+1.4*(1-np.exp(-tt*60))))*np.exp(-tt*42)*g*.7, 1., p)
TPV = voice("tp"); TPR = reverse(TPV)
# ================================================ 장면별
# S01: 어둠. 빗장. 문. 바람이 들어옴
room_("S01", 0, "S01", 4.6, .9, .35, 1.3, fi=1.2, fo=1.0); breath(cl, "S01", .55, "long", .040); boards(rm, [at("S01", 1.25)], .07, .2); rm.put(at("S01", 2.02), clip("386195", 0, .42, .34, 80), 1., .15); breath(cl, "S01", 2.62, "in", .035); rm.put(at("S01", 3.24), clip("216881", .44, 3.0, .30, 70, 7000, fo=.5), 1., .1); out_("S01", 3.35, "S02", 0, 1.35, fi=1.3, fo=.02, whistle=.5); am.put(at("S01", 3.4), amb("422863", 3.2, g=.028, lo=150, hi=2400, fi=.7, fo=2.2))
# S02~S04: 바깥
out_("S02", 0, "S03", 0, .75, fi=.02, fo=.02); breath(cl, "S02", .1, "in2", .030); breath(cl, "S02", 5.15, "out2", .030); boards(ex, [at("S02", 3.6)], .035, -.1)
out_("S03", 0, "S04", 0, 1.0, fi=.02, fo=.02, whistle=.8); [breath(ex, "S03", t, k, .030, -.45) for t, k in ((.55, "out"), (3.35, "out2"), (6.25, "long"), (9.05, "out"))]; ex.put(at("S03", 5.6), clip("95264", 8.0, 8.2, .030, 200, 3000, r=.7), 1., .5); out_("S04", 0, "S05", 0, .8, "407024", fi=.02, fo=.02, whistle=1.2)
# S05: 방 두 개
room_("S05", 0, "S06", 0, 1., .8, .7); rm.put(at("S05", .10), clip("378084", 0, .25, .10, 300), 1., .3); boards(rm, [at("S05", t) for t in (.9, 2.2, 3.7, 4.7)], .10, .15); breath(cl, "S05", .5, "in", .026); breath(cl, "S05", 4.35, "out2", .026); ticks("S05", 0, "S06", -.1, .020)
# S06~S09
out_("S06", 0, "S07", 0, .9, "407021", hi=2000, whistle=1.0, fi=.02, fo=.02); out_("S07", 0, "S07b", 0, .7, fi=.02, fo=.02); ex.put(at("S07", .35), crunch(3, .09)); ex.put(at("S07", .5), clip("97167", .4, 1.6, .06, 200, 6000, fo=.3)); ex.put(at("S07", 3.5), clip("97167", 2.0, 2.9, .045, 200, 6000, fo=.3)); breath(cl, "S07", 3.55, "out2", .022)
room_("S07b", 0, "S08", 0); ticks("S07b", 0, "S08", -.05, .026); rm.put(at("S07b", .05), clip("387926", 2.04, 3.07, .035, 300), 1., .1)
out_("S08", 0, "S09", 0, 1.0, "407024", fi=.02, fo=.02, whistle=.7)
for t, k in ((.35, 0), (2.7, 1), (4.95, 2)): ex.put(at("S08", t), clip("280205", (2.08, 5.62, 7.09)[k], (3.2, 5.95, 7.45)[k], .070, 150, 5000, fo=.15), 1., (.5, .55, .6)[k]); ex.put(at("S08", t+.5), crunch(k+2, .075), 1., .35)
out_("S09", 0, "S10", 0, .62, "407028", hi=1500, fi=.02, fo=.01); ex.put(at("S09", 2.3), clip("95264", 8.0, 8.2, .045, 150, 3000, r=.6), 1., .5); footfall(cl, at("S09", 5.02), 0, .26, 0., 5200); breath(ex, "S09", 5.12, "in2", .016, -.4); steps(ex, [at("S09", t) for t in (5.75, 6.12, 6.50, 6.85)], .040, -.4, 2)
# S10~S11: 무전기
room_("S10", 0, "S12", 0, .9, .8); d = at("S12")-at("S10"); _s = static(d, .050, 1); am.put(at("S10"), fade(_s, .004, .01)*curve(len(_s), [(0, 1.), (1.9, .75), (2.3, .34), (6.2, .34), (6.9, .7), (7.6, .60), (9.4, .55), (9.7, .28), (12.6, .28), (13.4, .5)]), 1., 0.)
_r = radio(TPR, 75, seed=2); _r2 = radio(TPR, 95, seed=5); vr.put(at("S10", .25), _r, .55, -.05); vr.put(at("S10", 4.2), _r2, .55, -.05); vr.put(at("S11", 1.0), radio(TPR, 70, seed=7), .50, .05); vr.put(at("S11", 4.7), fade(radio(TPR, 85, seed=9)[:n_(1.68)], .005, .01), .55, .05)
key(rm, at("S11", .02), .22, .2); am.put(at("S11"), fade(tape(6.4, .010), .02, .02)); ticks("S10", 0, "S12", -.05, .018)
# S12~S14c
room_("S12", 0, "S12b", 0); ticks("S12", 0, "S12b", -.05, .034)
room_("S12b", 0, "S13b", 0, .45, .25, .9); ticks("S12b", 0, "S13b", -.05, .013, hi=1500); [breath(cl, "S12b", t, k, .032) for t, k in ((.7, "out"), (4.4, "in"), (5.3, "long"))]; breath(cl, "S12b", 7.5, "in2", .036); breath(cl, "S13", 2.85, "out2", .026)
room_("S13b", 0, "S13c", 0); ticks("S13b", 0, "S13c", -.05, .040); rm.put(at("S13b", .46), clip("387927", 12.1, 14.25, .115, 250, 9000, fi=.02, fo=.05), 1., .15); rm.put(at("S13b", .1), clip("127555", 1.33, 1.46, .02, 200, 3000), 1., .2); footfall(ex, at("S13b", 3.12), 1, .085, -.45, 2300, .7)
room_("S13c", 0, "S14", 0, .45, .25, .9); ticks("S13c", 0, "S14", -.05, .013, hi=1500); ex.put(at("S13c", .05), clip("280205", 2.08, 3.52, .075, 150, 4000, fo=.5), 1., .3); ex.put(at("S13c", 1.35), clip("280205", 4.04, 4.53, .034, 150, 3000, fo=.3), 1., .3); breath(cl, "S13c", .15, "in", .034); breath(cl, "S13c", 6.25, "long", .036)
room_("S14", 0, "S14c", 0); ticks("S14", 0, "S14c", -.05, .034)
for i, a in enumerate((0, 1.5, 2.7, 3.8, 4.8)): footfall(ex, at("S14", a+.03), i, .13+.045*i, (-.3, .25, -.2, .2, 0)[i], 2100+650*i)
rm.put(at("S14b", 1.0), clip("387926", 2.04, 2.7, .07, 250), 1., .2); rm.put(at("S14b", 1.75), clip("387926", 2.4, 3.05, .07, 250), 1., .2)
room_("S14c", 0, "S15", 0, .9, .7); ticks("S14c", 0, "S15", -.05, .13, hi=8000, p=0.); breath(cl, "S14c", 2.2, "in2", .030)
# S15: 바람 한 점 없음. 얼음만 가끔
x = st(filt(rng.standard_normal(n_(6.8)), 60, 240))*.0035; am.put(at("S15"), fade(x, .4, .02)); [ex.put(at("S15", t), clip("263931", a, b, g, 900, 9000, r=1.5, fo=.1), 1., p) for t, a, b, g, p in ((1.05, .29, .43, .050, .1), (4.35, 2.08, 2.4, .036, .25), (6.35, .81, .95, .030, -.1))]
# S16~S21: 확인
am.put(at("S16"), fade(st(filt(rng.standard_normal(n_(at("S22")-at("S16"))), 60, 260))*.0060, .3, .02)); steps(ex, [at("S16", .04+k*.775) for k in range(10)], .15, .35, 0); [breath(cl, "S16", t, k, .046, .3) for t, k in ((.3, "out"), (1.05, "in"), (1.9, "out2"), (3.4, "out"), (4.9, "out2"), (6.3, "out"))]; ex.put(at("S16", 5.55), clip("398749", .07, 1.13, .050, 120, 2600, r=.55, fo=.2), 1., -.25)
steps(ex, [at("S18", .1), at("S18", .95)], .12, .1, 4); [breath(cl, "S18", t, k, g) for t, k, g in ((.45, "out", .045), (1.5, "in", .040), (3.35, "in2", .070), (6.9, "out2", .026), (10.25, "in", .050), (11.95 , "long", .060))]; ex.put(at("S18", 7.9), clip("398749", .07, 1.13, .060, 110, 2400, r=.48, fo=.25), 1., .05); ex.put(at("S18", 13.1), clip("95264", 8.0, 8.3, .050, 110, 2600, r=.5, fo=.2), 1., .05); cl.put(at("S18", 3.12), clip("97167", .4, .9, .05, 200, 6000, fo=.2))
_b = clip("434548", 2.2, 9.5, .070, 140, 7500, r=1.0, fi=.05, fo=.2); cl.put(at("S19", .1), _b); cl.put(at("S19", 7.0), clip("434548", 1.45, 2.75, .060, 140, 7500, fi=.05, fo=.05))
for t in (7.35, 7.62, 7.78, 8.02): cl.put(at("S19", t), clip("378084", 0, .12, .050, 600), 1., .25)
footfall(cl, at("S20", .80), 3, .62, 0., None, 1.6); cl.put(at("S20", .96), clip("378084", 0, .2, .10, 400), 1., .2); breath(cl, "S20", 1.02, "in2", .10); breath(cl, "S20", 2.3, "pair", .062); ex.put(at("S20", 2.5), clip("398749", .07, 1.13, .050, 110, 2400, r=.5, fo=.25), 1., 0.)
[breath(cl, "S21", t, k, .036) for t, k in ((.2, "out2"), (5.45, "in2"))]; steps(ex, [at("S21", 5.62), at("S21", 5.86), at("S21", 6.08), at("S21", 6.28)], .20, .1, 1)
# S22: 문, 빗장
rm.put(at("S22", -.05), clip("402464", 6.22, 6.8, .75, 40, r=.92, fo=.2)); steps(rm, [at("S22", .20)], .06); rm.put(at("S22", .72), clip("386195", 0, .42, .46, 80), 1., .2); [breath(cl, "S22", t, k, .075) for t, k in ((.25, "out2"), (1.25, "in2"), (1.75, "out"))]; room_("S22", 0, "S25a", 0, .9, .9, .55)
ticks("S22", 1.4, "S23", 0, .045); breath(cl, "S22b", .4, "mid", .060); boards(rm, [at("S22b", t) for t in (.55, 1.35, 2.5, 3.7)], .085, -.2); breath(cl, "S22b", 5.6, "in", .034)
ticks("S23", 0, "S25a", -.05, .036); [breath(cl, "S23", t, k, g) for t, k, g in ((.8, "out2", .036), (2.1, "in", .032), (3.25, "in2", .056), (6.2, "out2", .024), (8.6, "in", .036), (10.4, "long", .044))]
for i, a in enumerate((3.0, 5.2, 7.6)): footfall(rm, at("S23", a+.42), i+1, .34+.07*i, (-.75, -.55, -.35)[i], 1500, 1.8)
rm.put(at("S23", 9.6), clip("398749", .07, 1.13, .050, 90, 1200, r=.5, fo=.3), 1., -.4); breath(cl, "S24", 5.15, "in", .026); breath(cl, "S24", 8.6, "out2", .028); rm.put(at("S24", 8.55), clip("398749", .07, 1.13, .045, 90, 1200, r=.52, fo=.3), 1., -.4)
# S25a~S26
room_("S25a", 0, "S26", 4.02, .8, .7, .5, fo=.01); ticks("S25a", 0, "S25", -.05, .16, hi=9000, p=0.); ticks("S25", 0, "S26", -.05, .045); breath(cl, "S25", .6, "out", .042); breath(cl, "S25", 2.4, "in", .040); boards(rm, [at("S25", 1.4)], .05); key(rm, at("S25", 4.10), .20, .3); breath(cl, "S25b", .28, "in2", .085); rm.put(at("S25b", 2.4), clip("408741", .44, .60, .055, 900, r=1.9), 1., -.2); footfall(rm, at("S25c", .16), 2, .20, -.3, 1700, 1.6); breath(cl, "S25c", 1.0, "pair", .046)
ticks("S26", 0, "S26", 4.02, .30, cl, hi=11000, lo=90, p=0., g1=.42); [cl.put(at("S26", k), clip("408741", .44, .60, .10, 60, 900, r=.45), 1.) for k in range(5)]
# S27: 아무 소리도 없음. 그리고 두 번
am.put(at("S26", 4.6), fade(st(filt(rng.standard_normal(n_(at("S28", .55)-at("S26", 4.6))), 40, 170))*.0050, 1.5, .02)); footfall(rm, at("S27", 2.88), 0, .60, -.12, 2300, 2.); footfall(rm, at("S27", 4.68), 2, .66, .10, 2300, 2.2); rm.put(at("S27", 5.7), clip("398749", .07, 1.13, .085, 80, 1500, r=.42, fo=.4), 1., 0.); breath(cl, "S27", 5.2, "in", .030); rm.put(at("S27", 11.6), clip("398749", .07, .8, .050, 80, 1300, r=.40, fo=.4), 1., .1)
# S28~S30: 거꾸로 된 목소리, 돌린 테이프
_t = at("S28", .55); _d = at("S29", 2.62)-_t; _s = static(_d, .046, 4); am.put(_t, fade(_s, .002, .02)*curve(len(_s), [(0, 1.6), (.25, 1.), (4.6, .9), (4.9, .5), (_d, .45)])); rm.put(_t, clip("409094", 0, .3, .30, 100)); vr.put(at("S28", .80), radio(TPR, 60, seed=11, drive=6), .66, .25); vr.put(at("S28", 4.35), radio(TPR, 60, seed=12, drive=6), .52, .2); [breath(cl, "S28", t, k, .060) for t, k in ((.72, "in2"), (2.6, "out2"), (4.0, "in"))]
room_("S28", .55, "S31", 0, .7, .7, .5); _q = TPR[:n_(.55)]; vr.put(at("S29", 2.42), radio(warp(TPR[n_(.4):], np.linspace(1, .05, n_(.5))), 40, seed=3), .5, .1); rm.put(at("S29", 1.45), clip("371265", 0, .2, .08, 200), 1., -.1)
_v = np.concatenate([TPV, TPV]); _rate = np.abs(.55*np.sin(np.linspace(0, 7.5*np.pi, n_(2.5))))*lfo(n_(2.5), 2.5, 4, .5, 1.2); vr.put(at("S29", 2.62), fade(radio(warp(_v, _rate), 0, 200, 2200, 2., 6), .05, .15)*.8, .33, -.1); [rm.put(at("S29", 2.65+k*.41), clip("371265", 0, .15, .045, 300, r=.8+.05*(k % 3)), 1., -.1) for k in range(6)]; breath(cl, "S29", 1.6, "out2", .030); breath(cl, "S29", 5.75, "in", .038)
key(rm, at("S29", 6.60), .42, .1); _d = at("S30", 6.4)-at("S29", 6.62); _h = tape(_d, .017); am.put(at("S29", 6.62), _h*curve(len(_h), [(0, 0), (.5, 1), (_d-1.2, 1), (_d, 0)])[:, None])
_p = filt(np.tanh(filt(TPV, 210, 4200, 2)/np.abs(TPV).max()*1.6), 200, 4600); _w = warp(np.pad(_p, (0, 400)), 1+.0035*np.sin(2*np.pi*1.1*np.arange(len(_p))/SR)+.0012*np.sin(2*np.pi*6.3*np.arange(len(_p))/SR)); vr.put(at("S30", 2.2), norm(_w, .1), 1.0, 0.); [breath(cl, "S30", t, k, g) for t, k, g in ((.5, "in", .030), (5.55, "in2", .050), (8.5, "long", .050))]
# S31~S33b
room_("S31", 0, "S32", .2, .7, .8, .5); breath(cl, "S31", .2, "in", .032); rm.put(at("S31", 1.47), clip("386195", 0, .42, .34, 80), 1., .2); breath(cl, "S31", 2.2, "out", .034); rm.put(at("S31", 4.1), clip("376477", .12, .26, .20, 80), 1., .1)
rm.put(at("S31", 4.22), clip("398746", .60, 4.2, .26, 60, 6000, r=1.25, fo=.6), 1., 0.); out_("S32", .1, "S33b", 5.0, .55, "407014", hi=1300, fi=1.2, fo=.8); room_("S32", 0, "S34", 0, .6, .7, .3); boards(rm, [at("S32", t) for t in (.42, .88, 1.32, 1.74)], .060, -.1); breath(cl, "S32", 1.9, "in2", .070); breath(cl, "S32", 4.2, "out2", .036); [rm.put(at("S32", t), clip("398749", .07, 1.13, g, 80, 1700, r=r_, fo=.35), 1., .15) for t, g, r_ in ((3.0, .070, .45), (6.7, .100, .55), (8.6, .075, .42))]; rm.put(at("S32", 6.8), clip("127555", 2.14, 2.6, .06, 100, 2500, r=.6), 1., .15); rm.put(at("S32", 7.9), clip("280205", 2.08, 3.52, .050, 120, 2500, r=.7, fo=.4), 1., .15)
_t = T(at("S34")-at("S32", 6.15)); _l = (np.sin(2*np.pi*120*_t)+.5*np.sin(2*np.pi*240*_t+1)+.2*np.sin(2*np.pi*481*_t))*.0045*np.minimum(1, _t/.9)*(1+.15*np.sin(2*np.pi*.6*_t)); rm.put(at("S32", 6.15), fade(_l, .01, .6), 1., .1); rm.put(at("S32", 6.18), clip("414763", 0, .2, .12, 300), 1., .15); _f = filt(rng.standard_normal(n_(1.1)), 180, 1500)*np.exp(-((T(1.1)-.35)/.22)**2); rm.put(at("S32", 6.15), pk(_f, .085), 1., .15)
[breath(cl, "S33", t, k, g) for t, k, g in ((.85, "out", .040), (3.25, "in2", .044), (5.95, "long", .046))]; cl.put(at("S33b", .4), clip("97167", .4, 1.6, .035, 200, 5000, r=.8, fo=.4), 1., .2); cl.put(at("S33b", 2.9), clip("97167", 2.0, 2.9, .028, 200, 5000, r=.8, fo=.4), 1., -.2)
# S34~S35: 스물여섯 해
room_("S34", 0, "S36a", 0, .8, .9, .9, fi=.6); ticks("S34", 0, "S35", -.05, .022); [rm.put(at("S34", t), clip("127555", a, b, .075, 150, 6000, fo=.1), 1., .1) for t, a, b in ((.5, 1.33, 1.95), (1.5, 2.14, 2.6), (5.3, 3.25, 4.06), (6.5, 5.38, 5.95))]; key(rm, at("S35", .42), .26, .1); _h = tape(4.3, .012); am.put(at("S35", .45), fade(_h, .3, .05)); key(rm, at("S35", 4.35), .18, .1); breath(cl, "S35", .08, "in", .024)
# S36: 눈보라 (한 발씩, 이제 바로 들리는 소리)
_d = at("S37", .5)-at("S35", 4.7); _w = amb("393003", _d, g=.050, lo=70, hi=6500, fi=.4, fo=1.6)+amb("407029", _d, g=.040, lo=70, hi=2600, fi=.4, fo=1.6)+amb("422863", _d, g=.020, lo=250, hi=3800, fi=.4, fo=1.6)*lfo(n_(_d), .25, 3, .2, 1.4)[:, None]; am.put(at("S35", 4.7), _w*curve(len(_w), [(0, .4), (.4, 1), (12.1, .9), (12.7, .42), (15.4, .42), (16.4, .72), (_d, .5)])[:, None])
[footfall(ex, at("S36a", t), k, .17, .0, 2600, 1.3, rev=False) for k, t in enumerate((.6, 2.0, 3.4, 4.8, 6.2))]; [footfall(ex, at("S36b", t), k, .15, .1, 3000, 1.3, rev=False) for k, t in enumerate((.7,))]; ex.put(at("S36b", 2.6), clip("398749", .07, 1.13, .060, 90, 2400, r=.6, fo=.3), 1., .1); cl.put(at("S36d", .15), clip("97167", .4, 1.3, .060, 150, 5000, r=.8, fo=.3), 1., 0.)
for k in range(5): footfall(ex, at("S36c", .35+k*1.25), k, .17*(1-.08*k), .15, 2800, 1.2, rev=False)
steps(ex, [at("S36c", .15+k*.55) for k in range(11)], .070, -.15, 2)
# S37~S39
out_("S37", 0, "S38", .4, .42, "407021", hi=1500, fi=1.2, fo=.5); am.put(at("S37", .3), amb("392635", 7.6, g=.0105, lo=900, hi=9000, fi=1.5, fo=1.0)); ex.put(at("S37", 3.1), clip("391841", 0, 1.6, .026, 400, 4000, fo=.5), 1., -.6)
room_("S38", 0, "S39", 0, .5, 0, .4, fi=.3, fo=.02); [rm.put(at("S38", t), clip("371330", a, b, .11, 150, 8000, fo=.06), 1., .1) for t, a, b in ((.50, .53, 1.05), (1.02, 1.77, 2.33), (1.58, 3.18, 3.83), (2.20, 4.6, 5.09), (2.72, 5.82, 6.41), (3.28, 7.01, 7.61))]
out_("S39", -1.4, "S39", 8.5, .42, "407014", hi=1600, fi=1.3, fo=3.); [footfall(ex, at("S39", .15+k*1.22), k, .11*(1-.13*k), .1, 2600, 1.2, rev=False) for k in range(6)]; steps(ex, [at("S39", .0+k*.53) for k in range(13)], .050, -.1, 1)
# ---------------- 내레이션
def narr(k):
    x = voice(k); x = filt(x, 72); x = x+.22*filt(x, 3200, 9000); x = mono(comp(norm(x, .1), .16, 2.6)); e = np.sqrt(uniform_filter1d(x**2, n_(.03))); v = x[e > e.max()*.08]; return x*(.1/rms(v))
VON = np.zeros(len(vo.x), np.float32)
for k, t in NAR.items():
    if k == "tp": continue
    x = narr("tp" if k == "tp2" else k); (vr if k == "tp2" else vo).put(t, x, 1.0 if k != "tp2" else .95); VON[n_(t):n_(t)+len(x)] = 1
VON[n_(NAR["tp"]):n_(NAR["tp"])+len(TPV)] = 1
if __name__ == "__main__":
    N = len(vo.x); L = lambda x: x[:N]
    a = am.x+L(verb(rm.x, ROOM, .55))+L(verb(ex.x, OPEN, .22))+L(verb(cl.x, ROOM, .05)); v = L(verb(vo.x, ROOM, .10, .97))+L(verb(vr.x, ROOM, .45, .9)); [np.save(f"{SP}/a2/{n}.npy", x.astype(np.float32)) for n, x in (("fol", a), ("voc", v), ("von", VON))]
    for s, d, _ in CUT: i, j = n_(at(s)), n_(at(s)+d); q = np.abs(a[i:j]).max(1); print(f"{s}: sfx {lufs(a[i:j]):.0f} pk {20*np.log10(q.max()+1e-9):.0f} @{q.argmax()/SR:.2f} v {lufs(v[i:j]):.0f}", end=" | ")
    print()
