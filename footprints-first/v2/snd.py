"""소리 도구: 필터, 공간, 현악 표본 악기, 합성"""
import json, functools, zlib, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from scipy.ndimage import uniform_filter1d, maximum_filter1d, minimum_filter1d
SR = 44100; SP = "/tmp/claude-0/s/714883498024/scratchpad"; LIB = "/home/user/sgossner/vsco-2-ce/"; rng = np.random.default_rng(7)
def n_(t): return int(round(t*SR))
def T(d): return np.arange(n_(d))/SR
def st(x): return x if x.ndim == 2 else np.stack([x, x], 1)
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, "hp", fs=SR, output="sos"), x, axis=0)
    if hi: x = sosfilt(butter(o, min(hi, SR*.49), "lp", fs=SR, output="sos"), x, axis=0)
    return x
def env(n, a=.01, r=.05):
    e = np.ones(n); a = min(n_(a), n//2); r = min(n_(r), n-a)
    if a: e[:a] = np.sin(np.linspace(0, np.pi/2, a))**2
    if r: e[n-r:] *= np.cos(np.linspace(0, np.pi/2, r))**2
    return e
def fade(x, a=.01, r=.05): e = env(len(x), a, r); return x*(e[:, None] if x.ndim == 2 else e)
def curve(n, pts):
    """[(초, 값)] 꺾은선 (dB가 아니라 배율)"""
    t, v = zip(*pts); return np.interp(np.arange(n)/SR, t, v)
def scurve(n, pts):
    """부드러운 꺾은선"""
    t, v = np.array(pts, float).T; x = np.arange(n)/SR; i = np.clip(np.searchsorted(t, x)-1, 0, len(t)-2); u = np.clip((x-t[i])/np.maximum(t[i+1]-t[i], 1e-6), 0, 1); u = u*u*(3-2*u); return v[i]+(v[i+1]-v[i])*u
def pan(x, p):
    """p: -1(왼쪽)~1(오른쪽), 수 또는 배열. 스테레오면 좌우 균형"""
    p = np.asarray(p, float); a = (p+1)*np.pi/4; g = np.stack([np.cos(a)*np.ones(len(x)), np.sin(a)*np.ones(len(x))], 1)*1.414; return st(x)*g
class Bus:
    def __init__(s, dur): s.x = np.zeros((n_(dur)+SR, 2), np.float32)
    def put(s, t, x, g=1., p=None):
        x = st(x) if p is None else pan(x, p); i = n_(t)
        if i < 0: x = x[-i:]; i = 0
        n = min(len(x), len(s.x)-i)
        if n > 0: s.x[i:i+n] += (x[:n]*(g if np.isscalar(g) else np.asarray(g)[:n, None])).astype(np.float32)
        return s
def db(x): return 10**(x/20)
def rms(x): return float(np.sqrt((np.asarray(x, float)**2).mean())+1e-12)
def norm(x, r=.1): return x*(r/rms(x))
def pk(x, p=.5): return x*(p/(np.abs(x).max()+1e-9))
def rs(x, r):
    """재생 속도 r배 (높이도 같이 바뀜)"""
    q = np.arange(0, len(x)-1, r); i = q.astype(int); f = q-i
    if x.ndim == 2: f = f[:, None]
    return x[i]*(1-f)+x[i+1]*f
def warp(x, rate):
    """시간에 따라 바뀌는 재생 속도 (배열)"""
    q = np.cumsum(rate); q = q[q < len(x)-2]; i = q.astype(int); f = q-i
    if x.ndim == 2: f = f[:, None]
    return x[i]*(1-f)+x[i+1]*f
# ------------------------------------------------ 공간
def ir(rt=(3.2, 2.6, 1.1), pre=.022, seed=1, bands=(260, 2200), er=.5, cutl=110):
    """대역별 잔향 시간이 다른 합성 공간"""
    r = np.random.default_rng(seed); n = n_(max(rt)*1.15); t = np.arange(n)/SR; o = np.zeros((n, 2))
    for c in (0, 1):
        w = r.standard_normal(n); lo = filt(w, None, bands[0]); hi = filt(w, bands[1]); mid = w-lo-hi; o[:, c] = lo*np.exp(-6.9*t/rt[0])*1.5+mid*np.exp(-6.9*t/rt[1])+hi*np.exp(-6.9*t/rt[2])*.7
        o[:, c] *= np.minimum(1, t/.012+.15)
        for k in range(9): i = n_(r.uniform(.004, .075)); o[i:i+2, c] += r.choice([-1, 1])*er*rms(o[:n_(.1), c])*18*np.exp(-i/SR*18)
    o = np.concatenate([np.zeros((n_(pre), 2)), o]); o = filt(o, cutl); S = np.abs(np.fft.rfft(o, 2**18, axis=0)); f = np.fft.rfftfreq(2**18, 1/SR); b = (f > 300) & (f < 3000); return (o/np.sqrt((S[b]**2).mean(0))).astype(np.float32)      # 중역에서 1배
HALL = ir(); BIG = ir((5.5, 4.2, 1.6), .035, 2); ROOM = ir((.45, .38, .26), .004, 3, er=.8, cutl=170); OPEN = ir((.9, .7, .35), .05, 4, er=.2)
def verb(x, I, w=.3, dry=1.):
    x = st(x); y = np.stack([fftconvolve(x[:, c], I[:, c]) for c in (0, 1)], 1)*w; y[:len(x)] += x*dry; return y
# ------------------------------------------------ 표본 악기
_C = json.load(open(SP+"/a2/cat.json")); CAT = {}
for k, L in _C.items():
    off = {"sv": 0, "hp": 0}.get(k, 12); CAT[k] = [(p, m+off, 0. if abs(c) > .5 else c, r) for p, m, o, c, d, r, q in L]
@functools.lru_cache(400)
def load(p):
    x, sr = sf.read(p if p[0] == "/" else LIB+p, dtype="float32"); x = st(x)
    if sr != SR: x = resample_poly(x, SR, sr, axis=0).astype(np.float32)
    return x
def pick(inst, m, v=.5, k=0):
    """가장 가까운 음 가운데 세기 층을 고름"""
    L = CAT[inst]; d = min(abs(a[1]-m) for a in L); c = sorted([a for a in L if abs(a[1]-m) <= d+.01], key=lambda a: a[3]); 
    if inst in ("cp", "cc", "bp"): h = max(1, len(c)//2); c = c[:h] if v < .5 else c[h:]; return c[k % len(c)]
    return c[min(len(c)-1, int(v*len(c)))]
@functools.lru_cache(300)
def _sus(p):
    """지속음 구간 (앞의 어택과 뒤의 꺼짐을 뺀 부분)을 고른 세기로"""
    x = load(p); e = np.sqrt(np.maximum(uniform_filter1d((x**2).mean(1), 2205), 0)+1e-12); on = np.argmax(e > e.max()*.12); ok = np.nonzero(e > np.median(e[on:on+n_(5)])*.55)[0]; a = on+n_(.45); b = min(ok[-1], len(x))-n_(.25); b = max(b, a+n_(1.6)); y = x[a:b]; e2 = np.sqrt(np.maximum(uniform_filter1d((y**2).mean(1), n_(.8)), 0)+1e-12); y = y/np.maximum(e2, e2.max()*.2)[:, None]; return y, x[max(0, on-n_(.01)):a+n_(.5)]/rms(x[a:a+n_(.8)])
def loop(p, n, seed=0, xf=.55):
    """지속음을 이어 붙여 n 표본 길이로"""
    y, _ = _sus(p); r = np.random.default_rng(seed); X = n_(xf); o = np.zeros((n+X*2, 2), np.float32); i = 0; w0 = np.sqrt(np.linspace(0, 1, X))[:, None]; first = True
    while i < n+X:
        L = min(len(y), n_(r.uniform(2.2, 3.6))); s = r.integers(0, max(1, len(y)-L)); q = y[s:s+L].copy(); q[-X:] *= w0[::-1]
        if not first: q[:X] *= w0
        m = min(len(q), len(o)-i); o[i:i+m] += q[:m]; i += L-X; first = False
    return o[:n]
def hold(inst, m, d, v=.4, a=.5, r=1., seed=None, glide=None, vib=0.):
    """길게 끄는 음. m: 음높이(미디, 소수 가능), glide: [(초, 반음)] 미끄러짐. 세기는 고르게 (rms 약 .1)"""
    seed = zlib.crc32(f"{inst}{m}{d}{v}".encode()) if seed is None else seed; R = np.random.default_rng(seed); p, pm, c, _ = pick(inst, m, v); n = n_(d+r); sh = m-pm-c+R.normal(0, .035)
    if glide is None and not vib: k = 2**(sh/12); x = rs(loop(p, int(n*k)+4, seed), k)[:n]
    else:
        g = scurve(n, glide) if glide else np.zeros(n)
        if vib: g = g+vib*np.sin(2*np.pi*(4.7+.6*np.sin(np.arange(n)/SR*.7))*np.arange(n)/SR)
        k = 2**((sh+g)/12); x = warp(loop(p, int(k.sum())+SR, seed), k)[:n]
    return fade(x, a, r)*.1
def hit(inst, m, v=.5, k=0, d=None):
    """짧은 음 (피치카토, 스피카토, 하프, 글로켄)"""
    p, pm, c, _ = pick(inst, m, v, k); x = load(p); e = np.abs(x).max(1); on = np.argmax(e > e.max()*.06); x = rs(x[max(0, on-(260 if inst == 'pn' else 60)):], 2**((m-pm-c)/12)); x = x/np.abs(x).max()*.5; return fade(x[:n_(d)] if d else x, .004 if inst == 'pn' else .0008, .15)
def chord(inst, ms, d, v=.4, a=.8, r=1.2, spread=.7, **k):
    o = 0
    for i, m in enumerate(ms): q = 0 if len(ms) == 1 else (i/(len(ms)-1)*2-1)*spread; o = o+pan(hold(inst, m, d, v, a, r, **k), q)
    return o/np.sqrt(len(ms))
def play(p, a=0., b=None, g=.1, **k): x = load(p)[n_(a):n_(b) if b else None]; return norm(fade(x, k.get("fi", .005), k.get("fo", .05)), g)
# ------------------------------------------------ 합성
def lfo(n, f, seed=0, lo=0., hi=1.):
    """느리게 흔들리는 난수 곡선"""
    r = np.random.default_rng(seed); k = int(n/SR*f)+4; v = r.uniform(lo, hi, k); x = np.arange(n)/SR*f; i = x.astype(int); u = x-i; u = u*u*(3-2*u); return v[i]*(1-u)+v[i+1]*u
def sub(d, f=36., a=2., r=3., wob=.13, dirt=.8):
    """낮은 울림. dirt: 작은 스피커에서도 들리도록 얹는 배음"""
    t = T(d+r); y = np.sin(2*np.pi*f*t+.6*np.sin(2*np.pi*wob*t))*(1+.25*np.sin(2*np.pi*wob*1.7*t+1))+.35*np.sin(2*np.pi*f*2.003*t+1); z = np.tanh(y*(1.2+2.2*lfo(len(t), .35, int(f*7)))); z = filt(z-.75*np.clip(y, -1, 1), 75, 520); y = y+dirt*1.6*z*(.6+.4*np.sin(2*np.pi*.21*t+2)); return fade(st(y), a, r)*.17
def boom(f=42., d=2.8, k=2.2, drop=26.):
    """깊은 타격"""
    t = T(d); y = np.sin(2*np.pi*(f*t+drop*(1-np.exp(-t*22))/22))*np.exp(-t*k)*np.minimum(1, t/.003); z = filt(np.tanh(y*3.2), 85, 600)*np.exp(-t*3.2); return fade(y+.55*z+.10*filt(rng.standard_normal(len(t)), 90, 900)*np.exp(-t*26), .001, .3)*.55
def heart(g=1.):
    """심장 박동 한 번 (쿵-쿵)"""
    o = np.zeros(n_(.7))
    for q, w, f in ((0., 1., 46.), (.27, .62, 54.)): t = T(.34); y = np.sin(2*np.pi*(f*t+9*(1-np.exp(-t*40))/40))*np.exp(-t*15)*np.minimum(1, t/.006); i = n_(q); o[i:i+len(y)] += y*w
    return o*.5*g
def noise(d, lo=None, hi=None, seed=None): r = np.random.default_rng(seed) if seed is not None else rng; return filt(r.standard_normal(n_(d)), lo, hi)
def reverse(x): return x[::-1].copy()
def swell(x, d): """앞으로 빨려 오는 소리: 끝에서 가장 큼"""; y = reverse(x[:n_(d)]); return fade(y, .3, .012)
def comp(x, th=.25, ratio=3., a=.008, r=.18):
    """간단한 압축기"""
    e = np.abs(st(x)).max(1); e = uniform_filter1d(maximum_filter1d(e, n_(r*.5)), n_(a+.03)); g = np.where(e > th, (th/np.maximum(e, 1e-9))**(1-1/ratio), 1.); return st(x)*g[:, None]
def limit(x, c=.89):
    e = np.abs(x).max(1); g = np.minimum(1, c/np.maximum(e, 1e-9)); w = n_(.006); g = uniform_filter1d(minimum_filter1d(g, 2*w+1), w); return x*g[:, None]
def kw(x):
    """K 가중 (방송 음량 기준)"""
    from scipy.signal import lfilter
    b = [1.5308412300498355, -2.6509799951536985, 1.1690790799210682]; a = [1, -1.6636551132560204, .7125954280732254]; b2 = [1, -2, 1]; a2 = [1, -1.9891696736297957, .9891990357870394]
    return lfilter(b2, a2, lfilter(b, a, x, axis=0), axis=0)
def lufs(x): return -.691+10*np.log10((kw(st(x))**2).mean(0).sum()+1e-12)
