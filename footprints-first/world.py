"""무대: 관측소 능선 / 숲 / 언 호수, 나무 스프라이트, 하늘 프리셋."""
import os, math, numpy as np, cv2
from numba import njit
import engine as en
from engine import F, FM, fbm, eroded, noised, make_map, env
import actors as ac
from actors import Prims, V, nrm
CACHE = os.environ.get("FP_CACHE", "/tmp/fp_cache"); os.makedirs(CACHE, exist_ok=True)

def cached(name, fn):
    p = f"{CACHE}/{name}.npz"
    if os.path.exists(p): return dict(np.load(p))
    d = fn(); t = p+f".{os.getpid()}.npz"; np.savez(t, **d); os.replace(t, p); return d

@njit(**FM)
def farmap(n, cs, o, seed, base, amp):
    H = np.empty((n, n), np.float32)
    for j in range(n):
        for i in range(n):
            x = o+i*cs; z = o+j*cs
            h = base+amp*eroded(x/2600+seed, z/2600-seed*.7, 10)+0.35*amp*fbm(x/7000+seed, z/7000, 3)
            r = math.sqrt(x*x+z*z); w = en.ss(500., 3400., r); lo = -90-0.10*min(r, 1500.)+40*fbm(x/420+seed, z/420, 5)
            H[j, i] = lo+(h-lo)*w
    return H

@njit(**FM)
def grid_fbm(n, cs, ox, oz, sc, octv, sd):
    H = np.empty((n, n), np.float32)
    for j in range(n):
        for i in range(n): H[j, i] = fbm((ox+i*cs)/sc+sd, (oz+j*cs)/sc-sd, octv)
    return H

SS = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
SUN = nrm((-.62, .46, .50))       # 달
FARM = (1024, 22., -11264.)
def far(sun, seed=3.1, base=-470., amp=760.): return make_map(farmap(*FARM, seed, base, amp), FARM[1], FARM[2], FARM[2], sun, soft=.12)

def _pack(near, fr): return {**{"n"+k: v for k, v in near.items()}, **{"f"+k: v for k, v in fr.items()}}
def _unpack(d): return dict(near={k[1:]: v for k, v in d.items() if k[0] == "n"}, far={k[1:]: v for k, v in d.items() if k[0] == "f"})

def sample(loc, x, z): return float(en.height(float(x), float(z), loc["near"]["H"], loc["near"]["m"], loc["far"]["H"], loc["far"]["m"]))
def ground(loc, damp=.10): return lambda x, z: sample(loc, x, z)+damp*float(en.tsamp(en.TD, x/40, z/40))

# -------------------------------------------------------------- 나무
def _conifer(seed):
    rng = np.random.default_rng(seed); P = Prims(); H = 8.; P.cap((0, -.2, 0), (0, H*.97, 0), .15, .02, "bark", 0); P.new()
    n = 27; lean = rng.uniform(-.02, .02, 2)
    for i in range(n):
        u = (i+rng.uniform(-.2, .2))/n; y = .55+u*(H-.75); R = (1.62*(1-u)**.86+.07)*rng.uniform(.82, 1.12)
        nb = max(4, int(9-4*u)); a0 = rng.uniform(0, 6.3)
        for b in range(nb):
            a = a0+b*2*math.pi/nb+rng.uniform(-.25, .25); r = R*rng.uniform(.72, 1.1); d = V(math.cos(a), 0, math.sin(a)); sd = V(-d[2], 0, d[0])
            o = V(lean[0]*y, y, lean[1]*y); tip = o+d*r+V(0, -.30*r-.05, 0); mid = o+d*r*.5+V(0, -.06*r, 0)
            P.cap(o, mid, .05, .075*(.5+r*.4), "needle", .04).cap(mid, tip, .075*(.5+r*.4), .018, "needle", .04)
            nt = max(2, int(6*r))
            for q in range(nt):
                w = .25+.72*(q+.5)/nt; p = o*(1-w)+tip*w+V(0, .06*r*math.sin(w*3.1), 0); sg = 1 if q % 2 else -1; l = .34*r*(1.12-w)+.07
                e = p+sd*sg*l*rng.uniform(.7, 1.1)+d*l*.55+V(0, -.22*l-.02, 0); P.cap(p, e, .038, .012, "needle", .02)
            if rng.random() < .86:
                s0 = o*.72+tip*.28+V(0, .085, 0); s1 = o*.12+tip*.88+V(0, .045, 0); m_ = (s0+s1)/2+V(0, .05*r+.012, 0); w = .055+.055*r*rng.uniform(.5, 1.1)
                P.new(); P.cap(s0, m_, w*.6, w, "snow", .05).cap(m_, s1, w, w*.42, "snow", .05); P.new()
    return P.arr()

def sprite(seed, w=288, h=640):
    def make():
        P = _conifer(seed); ms = (ac.MA, ac.MS.copy(), ac.ME0); ms[1][ac.M["needle"]][3] = 1.
        D = 60.; f = h/8.25*D; cam = en.camera((0, 4.0, -D), 0, f, h/2-.0, w, h)
        T = np.full((h, w), 1e9); C = np.zeros((h, w, 3), F); A = np.zeros((h, w), F); DS = np.zeros((h, w, 7), F)
        en.render_sdf(cam, en.NOBASIS, P, *ms, T, C, env(), en.CL, en.L0, en.E0, A, DS, 12, .9, False, False)
        S = np.zeros((h, w, 8), F); S[..., 0:3] = DS[..., 3:6]; S[..., 3] = 1; S[..., 4] = DS[..., 0]; S[..., 5] = DS[..., 1]; S[..., 6] = -DS[..., 2]
        x = np.abs(np.arange(w)-w/2)/(w/2); S[..., 7] = DS[..., 6]*(.62+.38*np.clip(x*1.6, 0, 1))[None]
        S *= A[..., None]; return dict(S=S)
    return cached(f"tree{seed}", make)["S"]

def top_sprite(seed=1, n=256):
    def make():
        P = _conifer(seed); ms = (ac.MA, ac.MS.copy(), ac.ME0); ms[1][ac.M["needle"]][3] = 1.
        cam, bs = en.look((0, 70., 0), (0, 0, 0), n/3.9*66., n, n, up=(0, 0, 1)); T = np.full((n, n), 1e9); C = np.zeros((n, n, 3), F); A = np.zeros((n, n), F); DS = np.zeros((n, n, 7), F)
        en.render_sdf(cam, bs, P, *ms, T, C, env(), en.CL, en.L0, en.E0, A, DS, 12, .9, False, False)
        S = np.zeros((n, n, 8), F); S[..., 0:3] = DS[..., 3:6]; S[..., 3] = 1; S[..., 4] = DS[..., 0]; S[..., 5] = DS[..., 2]; S[..., 6] = DS[..., 1]; S[..., 7] = DS[..., 6]
        return dict(S=S*A[..., None])
    return cached(f"top{seed}", make)["S"]

def atlas():
    sp = [sprite(s) for s in (1, 2, 3, 4)]; out = []; lv = []
    for S in sp:
        rows = []; y = 0; L = S; lv = []
        while L.shape[0] >= 10:
            r = np.zeros((L.shape[0], S.shape[1], 8), F); r[:, :L.shape[1]] = L; rows.append(r); lv.append([y, L.shape[0], L.shape[1]]); y += L.shape[0]
            L = np.dstack([cv2.resize(L[..., k:k+4], (max(4, L.shape[1]//2), L.shape[0]//2), interpolation=cv2.INTER_AREA) for k in (0, 4)])
        out.append(np.concatenate(rows))
    return np.stack(out), np.array(lv, np.int64)

def scatter(loc, x0, x1, z0, z1, gap, seed, keep, hr=(6., 11.)):
    rng = np.random.default_rng(seed); o = []; H = {}
    for _ in range(int((x1-x0)*(z1-z0)/gap**2*3)):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1); k = (int(x//gap), int(z//gap))
        if k in H or rng.random() > keep(x, z): continue
        H[k] = 1; h = rng.uniform(*hr); o.append([x, sample(loc, x, z)-.12, z, h, h*.45, rng.integers(4), rng.random(), rng.choice([-1, 1])])
    return np.array(o, np.float64).reshape(-1, 8)

def tree_shadow(trees, cx, cz, sun, n=1024, cs=.16, dens=.78):
    S = np.ones((n, n), F); ox, oz = cx-n*cs/2, cz-n*cs/2; d = -np.array([sun[0], sun[2]]); d /= np.hypot(*d); L = math.hypot(sun[0], sun[2])/sun[1]; p = np.array([-d[1], d[0]]); q = np.zeros((n, n), np.uint8)
    for x, _, z, h, w, *_r in trees:
        b = np.array([x, z]); pts = []
        for u, r in ((.0, .10), (.07, .12), (.08, .92), (.3, .70), (.31, .84), (.55, .44), (.56, .56), (.8, .16), (.81, .24), (1., .0)): pts.append((b+d*h*L*u+p*w*.42*r, b+d*h*L*u-p*w*.42*r))
        poly = np.array([a for a, _ in pts]+[c for _, c in pts[::-1]]); poly = ((poly-[ox, oz])/cs*16).astype(np.int32)
        if poly.max() < 0 or poly.min() > n*16: continue
        cv2.fillPoly(q, [poly], 255, cv2.LINE_AA, 4)
    a = cv2.GaussianBlur(q.astype(F)/255, (0, 0), 1.6)
    return (1-dens*a).astype(F), np.array([cs, ox, oz])

# -------------------------------------------------------------- 무대
RIDGE = 172.
def spine(z): return 13*np.sin(z/52.)*SS(6, 60, z)
def loc_station():
    def make():
        fr = far(SUN); n, cs = 1024, .7; ox, oz = -358., -250.
        x = ox+np.arange(n)*cs; z = oz+np.arange(n)*cs; X, Z = np.meshgrid(x, z)
        prof = np.where(Z < -13, -.30*np.maximum(0, -13-Z)**1.10, 0)+31*SS(12, RIDGE, Z)-.34*np.maximum(0, Z-RIDGE-6)**1.05
        w = np.abs(X-spine(Z)-1.5); sh = 15-6*SS(10, 60, Z); drop = .46*np.maximum(0, w-sh)**1.10
        r = np.hypot(X, Z); nz = grid_fbm(n, cs, ox, oz, 38., 6, 4.4)
        loc = prof-drop+nz*(7.5*SS(16, 90, r)*(.35+.65*SS(4, 30, w))+.05)
        g = np.meshgrid(x, z); f = cv2.remap(fr["H"], ((g[0]-FARM[2])/FARM[1]).astype(F), ((g[1]-FARM[2])/FARM[1]).astype(F), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        e = np.maximum(np.abs(X), np.abs(Z-108)); b = SS(150, 345, e); return _pack(make_map(loc*(1-b)+f*b, cs, ox, oz, SUN, soft=.10), fr)
    L = _unpack(cached("station", make))
    pth = ac.Path([(0, .6), (0, 4.), (.3, 12), (spine(30.), 30), (spine(60.), 60), (spine(95.), 95), (spine(135.), 135), (spine(RIDGE), RIDGE), (spine(RIDGE)+4, RIDGE+40)])
    L["path"] = pth
    def keep(x, z):
        w = abs(x-float(spine(z))-1.5); return (0 if w < 17+6*math.sin(z*.13) else .55*(.35+.65*min(1, max(0, (w-17)/26)))) if z < 135 else 0
    t = scatter(L, -120, 120, -70, 140, 3.4, 5, keep, (4.2, 8.6)); L["trees"] = t; L["tshadow"] = tree_shadow(t, 0, 45, SUN); return L

def loc_forest(seed=2, amp=2.6, paths=(), clear=2.0, dens=.8, rng=(-90, 90, -90, 90), open_=None, sun=SUN, gap=2.9, name="forest"):
    def make():
        fr = far(sun, 5.3); n, cs = 1024, .32; ox = oz = -n*cs/2
        H = grid_fbm(n, cs, ox, oz, 46., 4, seed)*amp+grid_fbm(n, cs, ox, oz, 9., 3, seed+3)*.28
        return _pack(make_map(H, cs, ox, oz, sun, soft=.10), fr)
    L = _unpack(cached(f"{name}{seed}", make)); P = np.concatenate([p.p for p in paths]) if paths else np.zeros((0, 2))
    def keep(x, z):
        if len(P) and np.min((P[:, 0]-x)**2+(P[:, 1]-z)**2) < (clear+.8*math.sin(x*1.3+z))**2: return 0
        return dens*(open_(x, z) if open_ else 1)
    t = scatter(L, *rng, gap, seed+9, keep); L["trees"] = t; L["tshadow"] = tree_shadow(t, 0, 0, sun); return L

SUNL = nrm((-.50, .24, .83))
def loc_lake():
    def make():
        fr = far(SUNL, 7.7, -160., 620.); n, cs = 1024, .5; ox = oz = -256.
        x = ox+np.arange(n)*cs; X, Z = np.meshgrid(x, x); q = grid_fbm(n, cs, ox, oz, 60., 4, 1.7)
        d = np.hypot(X/1.35, Z)-72-26*q; H = .30*np.maximum(0, d)**.92*SS(0, 14, d)+q*7*SS(4, 70, d)
        g = cv2.remap(fr["H"], ((X-FARM[2])/FARM[1]).astype(F), ((Z-FARM[2])/FARM[1]).astype(F), cv2.INTER_CUBIC)
        b = SS(150, 250, np.maximum(np.abs(X), np.abs(Z))); H = H*(1-b)+np.maximum(g, -10)*b
        return _pack(make_map(H, cs, ox, oz, SUNL, 1-SS(-1.2, 1.2, d), soft=.10), fr)
    L = _unpack(cached("lake", make)); mk = L["near"]["MK"]; m = L["near"]["m"]
    def keep(x, z): return 0 if en.bil(mk, m, x, z) > .01 or sample(L, x, z) < .35 else .75
    t = scatter(L, -150, 150, -120, 150, 3.3, 3, keep, (6, 11)); L["trees"] = t; L["tshadow"] = tree_shadow(t, 0, 0, SUNL, cs=.28); return L

# -------------------------------------------------------------- 하늘
def night(time=0., **k):
    d = dict(sun=SUN, suncol=(.42, .56, .86), zen=(.0045, .011, .032), hor=(.040, .075, .150), fog=(.030, .058, .118), fogd=.00020, ambcol=(.045, .080, .165), stars=.9, cloud=.34, time=time, cloudcol=(.045, .070, .120))
    d.update(k); return env(**d)
def dawn(time=0., **k):
    d = dict(sun=(-.80, .150, .52), suncol=(1.55, .86, .52), zen=(.10, .17, .33), hor=(.62, .43, .40), fog=(.42, .36, .42), fogd=.00024, ambcol=(.20, .25, .40), stars=0., cloud=.45, moonI=0., time=time, cloudcol=(.52, .36, .36), glow=.55, gradk=5., rim=.8)
    d.update(k); return env(**d)
def storm(time=0., **k):
    d = dict(sun=SUN, suncol=(.10, .14, .21), zen=(.035, .055, .095), hor=(.060, .090, .145), fog=(.060, .090, .145), fogd=.048, ambcol=(.080, .118, .195), stars=0., cloud=0., moonI=0., glow=.0, time=time, skyfog=1, sparkle=.0, wind=3.2)
    d.update(k); return env(**d)

# -------------------------------------------------------------- 얼음 금
def cracks(cx, cz, seed=4, size=26., n=3072, avoid=None, speed=9.):
    rng = np.random.default_rng(seed); A = np.zeros((n, n), F); cs = size/n; ox, oz = cx-size/2, cz-size/2
    def run(x, z, a, t, L, w_, dep):
        while L > 0:
            st = rng.uniform(.12, .34); a += rng.normal(0, .20); x2, z2 = x+math.sin(a)*st, z+math.cos(a)*st
            if avoid is not None:
                for px, pz in avoid:
                    if (x2-px)**2+(z2-pz)**2 < .62**2: a += .9; x2, z2 = x+math.sin(a)*st, z+math.cos(a)*st
            t += st/speed*rng.uniform(.6, 1.9); L -= st
            cv2.line(A, (int((x-ox)/cs), int((z-oz)/cs)), (int((x2-ox)/cs), int((z2-oz)/cs)), float(t+.02), w_); x, z = x2, z2
            if dep < 3 and rng.random() < .17: run(x, z, a+rng.choice([-1, 1])*rng.uniform(.5, 1.2), t, L*.55, 2, dep+1)
    for q in range(9): run(cx, cz, q*.698+rng.uniform(-.25, .25), 0., rng.uniform(5, 12), 4, 0)
    return A, np.array([cs, ox, oz])
