"""설원, 발자국, 깃발, 숲, 오두막 바깥. 앞벽이 y=0, 들판은 +Y, 발자국은 x=0을 따라 숲까지."""
from kit import *
import thing
from scipy.ndimage import gaussian_filter, map_coordinates
N_PRINT = 40; Y0 = 2.35; STEP = 1.70; FOREST = 71.5
def print_pos(i): return (.17 if i % 2 else -.17, Y0+(i-1)*STEP)              # i = 1..40, 발끝 +Y
PAIR = [(-.17, .98), (.17, .98)]                                              # 문을 마주 본 한 쌍, 발끝 -Y
_n = {}
def fnoise(x, y, scale, seed=0, octs=4):
    """부드러운 값 잡음 (넓은 좌표도 이음매 없음)"""
    o = np.zeros(np.shape(x)); a = 1; t = 0
    for k in range(octs):
        q = (seed, k)
        if q not in _n: _n[q] = np.random.default_rng(seed*31+k).standard_normal((256, 256)).astype(np.float32)
        o = o+a*map_coordinates(_n[q], [np.asarray(y)*scale*2**k+17.3*k, np.asarray(x)*scale*2**k+5.1*k], order=1, mode="grid-wrap") if False else o+a*_val(_n[q], np.asarray(x)*scale*2**k+5.1*k, np.asarray(y)*scale*2**k+17.3*k); t += a; a *= .5
    return o/t
def _val(T, x, y):
    x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); u = x-x0; v = y-y0; u = u*u*(3-2*u); v = v*v*(3-2*v); a = T[y0 & 255, x0 & 255]; b = T[y0 & 255, (x0+1) & 255]; c = T[(y0+1) & 255, x0 & 255]; d = T[(y0+1) & 255, (x0+1) & 255]; return (a*(1-u)+b*u)*(1-v)+(c*(1-u)+d*u)*v
_pm = {}
def _stamp(side, kind="thing"):
    k = (side, kind)
    if k not in _pm:
        r = .002; xs = np.arange(-.20, .20, r); ys = np.arange(-.40, .40, r)
        if kind == "thing": P = thing.foot_print(xs, ys, side)
        else:                                                                    # 사람 부츠
            X, Y = np.meshgrid(xs, ys); L = kind[1]; q = Y/L*.30; w = .047*(1+.18*np.sin((q+.02)*17)-.16*(np.abs(q+.045) < .03)); P = np.where((np.abs(X-side*.006*np.sin(q*14)) < w*L/.30) & (((q/.15)**4+(X/(w*L/.30+1e-6))**4) < 1), 1., 0); P = P*(.86+.14*(np.sin(Y*2*np.pi/.017) > 0))
        m = (P > .3).astype(float); rng = np.random.default_rng(side+3); nz = gaussian_filter(rng.standard_normal(P.shape), 6); nz /= nz.std(); nz2 = gaussian_filter(rng.standard_normal(P.shape), 14); nz2 /= nz2.std()
        wall = gaussian_filter(P, 2.3); rim = gaussian_filter(m, 11)*(1-gaussian_filter(m, 3)); rim = gaussian_filter(rim*np.clip(1+.30*nz+.40*nz2, .1, 2), 2.); _pm[k] = (xs, ys, -wall*(1+.05*nz), np.clip(rim, 0, None))
    return _pm[k]
def stamp(X, Y, Z, x, y, side, rot=0., depth=.12, rim=.045, kind="thing"):
    """발자국을 높이장에 찍음. rot: 발끝 방향(도, 0=+Y)"""
    xs, ys, D, R = _stamp(side, kind); a = math.radians(rot); dx = X-x; dy = Y-y; m = (np.abs(dx) < .42) & (np.abs(dy) < .42)
    if not m.any(): return Z
    c, s = math.cos(a), math.sin(a); u = c*dx[m]+s*dy[m]; v = -s*dx[m]+c*dy[m]; co = [(v-ys[0])/.002, (u-xs[0])/.002]; Z[m] += depth*map_coordinates(D, co, order=1, mode="constant")+rim*map_coordinates(R, co, order=1, mode="constant"); return Z
class Field:
    def __init__(s, prints=range(1, 41), pair=True, boots=(), depth=.115, seed=2, drift=1., kids=()): s.pr = list(prints); s.pair = pair; s.boots = list(boots); s.depth = depth; s.seed = seed; s.drift = drift; s.kids = list(kids)
    def h(s, X, Y, fine=True, fade=None):
        Z = .16*s.drift*fnoise(X, Y, .045, 5, 3)*np.clip((np.abs(X)-1.2)/8, 0, 1)*np.clip((Y-1)/6, 0, 1); Z += .012*fnoise(X, Y*.55, .7, 6, 3)*np.clip((Y-1.4)/3, .25, 1)
        if fine: Z += .0040*fnoise(X*1.0, Y*.6, 6., 7, 2)
        if fade is not None: Z += fade*(.0011*fnoise(X, Y*.8, 20., 12, 3)+.0005*fnoise(X, Y, 90., 8, 2))
        Z0 = Z.copy()
        for i in s.pr: x, y = print_pos(i); Z = stamp(X, Y, Z, x, y, 1 if i % 2 else -1, 0, s.depth, .022)
        s.Z0 = Z0
        if s.pair: Z = stamp(X, Y, Z, PAIR[0][0], PAIR[0][1], 1, 180, .19, .024); Z = stamp(X, Y, Z, PAIR[1][0], PAIR[1][1], -1, 180, .19, .024)
        for (x, y, r, sd) in s.boots: Z = stamp(X, Y, Z, x, y, sd, r, .075, .016, ("boot", .29))
        for (x, y, r, sd) in s.kids: Z = stamp(X, Y, Z, x, y, sd, r, .055, .012, ("boot", .19))
        return Z
    def build(s, mat_, fine=(), strip=.025, ys=(0.0, 72.), far=True, wide=3.):
        """fine: [(x0, x1, y0, y1, 간격), ...]"""
        done = []
        def patch(x0, x1, y0, y1, r, holes, f=True):
            xs = np.arange(x0, x1+r*.5, r); ys_ = np.arange(y0, y1+r*.5, r); X, Y = np.meshgrid(xs, ys_); fd = np.clip(np.minimum(np.minimum(X-x0, x1-X), np.minimum(Y-y0, y1-Y))/.25, 0, 1) if r < .012 else None; Zz = s.h(X, Y, f, fd); dp = np.clip((s.Z0-Zz)/.11, 0, 1.4).ravel(); v, q = grid(xs, ys_, Zz); c = v[q].mean(1)
            for a in holes:
                if len(a) > 4: e = 1e-3; ins = ((v[q][..., 0] > a[0]+e) & (v[q][..., 0] < a[1]-e) & (v[q][..., 1] > a[2]+e) & (v[q][..., 1] < a[3]-e)); q = q[~(ins.any(1) | ((c[:, 0] > a[0]) & (c[:, 0] < a[1]) & (c[:, 1] > a[2]) & (c[:, 1] < a[3])))]; continue
                q = q[~((c[:, 0] > a[0]+r) & (c[:, 0] < a[1]-r) & (c[:, 1] > a[2]+r) & (c[:, 1] < a[3]-r))]; c = v[q].mean(1)
            mesh("snow", v, q, mat_, attrs={"dep": dp}); done.append((x0, x1, y0, y1))
        for a in fine: patch(*a, [])
        if strip: patch(-wide, wide, ys[0], ys[1], strip, list(done))
        if far: patch(-30.4, 30.4, 0, 80, .2, list(done)); patch(-160, 160, -120, 240, 1.6, [(-30.4, 30.4, 0, 80, 1)], False)
        return s
def snow_mat(close=False, tint=(.80, .835, .89), glint=1., hole=0.):
    def b(n, p):
        co = n.pos(); g = n.noise(900 if close else 220, 3, .75, co=co); vo = n("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 620. if close else 170.}); r = n("ShaderNodeSeparateColor", {"Color": vo.outputs["Color"]}).outputs; sp = n.math("GREATER_THAN", r[0], 1-.012*glint)
        n.set(p, "Roughness", n.math("SUBTRACT", .82, n.math("MULTIPLY", sp, .62))); dp = n("ShaderNodeAttribute", attribute_name="dep").outputs["Fac"]; n.set(p, "Base Color", n.mix(n.ramp(dp, [(.03, 0.), (.40, .97)] if hole else [(.12, 0.), (1., .86)]), tint, tuple(a*(1-.86*hole) for a in (.115, .165, .235)))); b1 = n.bump(n.math("ADD", n.math("MULTIPLY", g, .8), n.math("MULTIPLY", n.noise(90, 4, .7, co=co), 1.1)), .32 if close else .22, .006)
        nv = n("ShaderNodeVectorMath", {"Vector": vo.outputs["Color"], 1: (-.5, -.5, -.2)}, operation="ADD").outputs[0]; nv = n("ShaderNodeVectorMath", {0: b1, 1: nv}, operation="ADD").outputs[0]; nv = n("ShaderNodeVectorMath", {0: nv}, operation="NORMALIZE").outputs[0]; mx = n("ShaderNodeMix", data_type="VECTOR"); n.set(mx, 0, sp); n.set(mx, 4, b1); n.set(mx, 5, nv); n.set(p, "Normal", mx.outputs[1])
    return mat("snow", tint, .8, spec=.45, sss=.35 if close else 0, sssr=(.8, .95, 1.2), ssss=.012, build=b)
# ------------------------------------------------------------ 깃발
def flag_mats(): return mat("fl", (.62, .012, .010), .6, sheen=.2, trans=0), mat("rod", (.22, .22, .23), .45, .7), emat("refl", (1, .06, .04), .9)
def flag(i, fm, wave=0., t=0., refl=0., ground=0.):
    x, y = print_pos(i); x += .52 if i % 2 else .86; rng = np.random.default_rng(100+i); lean = rng.uniform(-.03, .03, 2); r = obj(f"flag{i}", None, (x, y+rng.uniform(-.06, .06), ground), (lean[0]+wave*.10*math.sin(t*9), lean[1]+wave*.16*math.sin(t*11+1), rng.uniform(-.4, .4))); cyl("rod", (0, 0, -.1), (0, 0, .92), .0042, fm[1], 8, parent=r); W, H, n = .26, .17, 14; u = np.linspace(0, 1, n); v = np.linspace(0, 1, 7); U, Q = np.meshgrid(u, v)
    dr = .55+.45*(1-wave*.5); X = U*W*(1-.35*dr); Z = .90-Q*H*(1-.30*U)-U*W*.62*dr; Y = .018*np.sin(U*8+rng.uniform(0, 6)+t*13*wave)*U*(1+wave); i_ = np.arange(7*n).reshape(7, n); o = mesh("cloth", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i_[:-1, :-1], i_[:-1, 1:], i_[1:, 1:], i_[1:, :-1]], -1).reshape(-1, 4), fm[0], sub=1, parent=r); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .0015
    if refl: cyl("tape", (0, 0, .70), (0, 0, .735), .0075, emat("rf%d" % i, (1, .10, .07), refl), 10, parent=r)
    return r
# ------------------------------------------------------------ 나무
def _twigs(p0, m, e, K, r, ln=.030, wd=.0060):
    """잔가지(p0->m->e 곡선)마다 바늘잎 K개. 바늘 하나 = 삼각형 하나"""
    n = len(p0); t = (np.arange(K)[None]+r.random((n, K)))/K; t = .04+.97*t; T = t[..., None]; P = (1-T)**2*p0[:, None]+2*T*(1-T)*m[:, None]+T*T*e[:, None]; a = 2*(1-T)*(m-p0)[:, None]+2*T*(e-m)[:, None]; a /= np.linalg.norm(a, axis=-1, keepdims=True)+1e-9
    q = r.normal(0, 1, (n, K, 3)); q[..., 2] += .25; q -= a*(q*a).sum(-1, keepdims=True); q /= np.linalg.norm(q, axis=-1, keepdims=True)+1e-9; th = np.radians(r.uniform(38, 66, (n, K))*(1-.5*t**3))[..., None]; d = a*np.cos(th)+q*np.sin(th); L = ln*r.uniform(.7, 1.15, (n, K, 1))*(1-.35*T**2); w = np.cross(d, r.normal(0, 1, (n, K, 3))); w = w/(np.linalg.norm(w, axis=-1, keepdims=True)+1e-9)*wd*.5
    v = np.stack([P-w, P+w, P+d*L], 2).reshape(-1, 3); i = np.arange(n*K)[:, None]*3; return v, np.concatenate([i, i+1, i+2, i+2], 1)
def _pillow(C, side, wv, th, tuck=.45, nu=9):
    """C(n,3) 중심선을 따라 얹힌 눈. 폭 wv와 두께 th가 0으로 잦아들어 끊긴 단면이 없음"""
    u = np.linspace(-1, 1, nu)[None, :, None]; return C[:, None]+side[:, None]*u*wv[:, None, None]+np.array([0, 0, 1.])*((th[:, None, None]*np.sqrt(1-u*u*.999)+.006)-tuck*wv[:, None, None]*u*u)
def conifer(seed, H=11., snow=1., needles=1., hi=False):
    """가지, 늘어진 잔가지, 가지 위에 쌓인 눈 (재질 0 줄기, 1 잎, 2 눈). hi: 카메라 가까이 서는 나무용 (같은 가지에 진짜 바늘잎과 둥근 눈)"""
    r2 = np.random.default_rng(seed+977); grid = lambda a, b: (lambda i: np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4))(np.arange(a*b).reshape(a, b))
    r = np.random.default_rng(seed); Vv, Ff, M, o = [], [], [], 0
    def put(v, f, m): nonlocal o; Vv.append(np.asarray(v, float)); f = np.asarray(f); f = np.concatenate([f, f[:, -1:]], 1) if f.shape[1] == 3 else f; Ff.append(f+o); M.append(np.full(len(f), m)); o += len(v)
    z = np.linspace(0, H, 22); R = .016*H*(1-z/H)**.8+.012; w = np.cumsum(r.normal(0, .014, (22, 2)), 0); w -= w[:1]; v, f = tube(np.concatenate([w, z[:, None]-.3], 1), R, 9, False); put(v, f, 0)
    fat = r.uniform(.17, .235); zb0 = r.uniform(.05, .13); nb = int(128*r.uniform(.85, 1.15)); qs = zb0+(1-zb0)*(np.arange(nb)+r.uniform(-.8, .8, nb))/nb; qs = np.clip(qs, zb0, .985); lop = r.uniform(0, 6.28)
    for k, q in enumerate(qs):
        a = k*2.39996+r.normal(0, .3); L = (fat*H*(1-q)**.92+.10)*r.uniform(.58, 1.18)*(1+.12*math.cos(a-lop)); L *= 1 if q > .2 else .6+2*q; zb = q*H; s = np.linspace(0, 1, 9); dr = r.uniform(.30, .62)*(1.25-q*1.15); hz = s*L*(1-.10*s*dr); vz = zb+(.16*q*s-dr*s**1.5+.16*dr*s**4)*L; d = np.array([math.cos(a), math.sin(a)]); n2 = np.array([-d[1], d[0]]); bow = r.normal(0, .05)*L*s**2; sp = np.stack([d[0]*hz+n2[0]*bow, d[1]*hz+n2[1]*bow, vz], 1); sp[:, :2] += w[min(21, int(q*21))]; v, f = tube(sp, .010*(1-s*.85)*(L/1.5)**.5+.002, 7 if hi else 4, False); put(v, f, 0)
        nt = max(6, int(L/.075*needles)); ts = np.linspace(.05, 1., nt)**.9; side = np.tile([1, -1], nt)[:nt*2]; tt = np.repeat(ts, 2)+r.normal(0, .015, nt*2); tl = (.36*L*(1-.70*tt)+.07)*r.uniform(.6, 1.3, nt*2); p0 = np.stack([np.interp(tt, s, sp[:, j]) for j in range(3)], 1); ang = np.radians(r.uniform(30, 66, nt*2)); td = np.stack([d[0]*np.cos(ang)+n2[0]*np.sin(ang)*side, d[1]*np.cos(ang)+n2[1]*np.sin(ang)*side, r.uniform(-.75, -.15, nt*2)], 1); wd = r.uniform(.022, .040, nt*2)*(1+L*.16); up = np.array([0, 0, 1.])
        m1 = p0+td*tl[:, None]*.5; e = p0+td*tl[:, None]-up*(tl*.16)[:, None]; pr = np.stack([td[:, 1], -td[:, 0], np.zeros(nt*2)], 1); pr /= np.linalg.norm(pr, axis=1, keepdims=True); hg = m1-up*(tl*r.uniform(.22, .55, nt*2)+wd)[:, None]; b = np.arange(nt*2)[:, None]*5
        if hi:
            K = int(np.clip(30+40*tl.mean()/.3, 26, 76)); put(*_twigs(p0, m1, e, K, r2), 1); h2 = p0*.35+m1*.65; h3 = h2*.4+hg*.6+td*(tl*.10)[:, None]; put(*_twigs(h2, h2*.5+h3*.5-up*.02, h3, K//2, r2, .026), 1); h4 = m1*.4+e*.6; put(*_twigs(h4, h4*.5+(h4+hg-m1)*.5, h4+(hg-m1)*.55+td*(tl*.12)[:, None], K//2, r2, .025), 1); wd = wd*.16; hg = m1-up*.012
        vv = np.stack([p0, m1+pr*wd[:, None], e, m1-pr*wd[:, None], hg], 1).reshape(-1, 3); put(vv, np.concatenate([b+[0, 1, 2, 3], b+[0, 4, 2, 2]]), 1)
        if snow and L > .3 and r.random() < .92:
            c = np.sin(np.pi*np.clip(s*.94+.05, 0, 1)); wv = .03+.17*L*c**.8*r.uniform(.5, 1.05); th = (.02+.050*L*c)*snow*r.uniform(.4, 1.3); rows = []
            for u in (-1, -.55, 0, .55, 1): rows.append(sp+np.concatenate([n2[None]*(u*wv*r.uniform(.6, 1.3, 9))[:, None], (th*(1-u*u)-.45*wv*u*u+.008)[:, None]], 1))
            g = np.stack(rows, 1); keep = r.random(9) < .86
            if hi:                                            # 둥글게 뭉친 눈: 폭과 두께가 잡음을 따라 0까지 잦아듦. 잔가지에도 조금씩
                q_ = np.linspace(.02, .985, 40); C = np.stack([np.interp(q_, s, sp[:, j]) for j in range(3)], 1); k_ = np.clip(.42+1.5*fnoise(q_*L*4.2+k*7.1, q_*0+k*3.3, 1., 31, 3), 0, 1.15)**.8*np.clip(np.minimum(q_/.07, (1-q_)/.05), 0, 1)**.5; c_ = np.sin(np.pi*np.clip(q_*.94+.05, 0, 1)); wv2 = (.02+.105*L*c_**.8)*k_*r2.uniform(.75, 1.1); th2 = (.022+.050*L*c_)*snow*r2.uniform(.7, 1.25)*k_; g2 = _pillow(C, np.repeat(np.append(n2, 0.)[None], 40, 0), wv2, th2); g2 = g2+(.010*fnoise(g2[..., 0]*9, g2[..., 1]*9+g2[..., 2]*5, 1., 33, 3)*np.minimum(1, wv2[:, None]/.05))[..., None]*np.array([.4, .4, 1.]); put(g2.reshape(-1, 3), grid(40, 9), 2)
                on = np.where(r2.random(nt*2) < .62)[0]
                for j_ in on:
                    q3 = np.linspace(.0, r2.uniform(.5, .95), 9)[:, None]; C3 = (1-q3)**2*p0[j_]+2*q3*(1-q3)*m1[j_]+q3*q3*e[j_]; k3 = np.sin(np.pi*np.linspace(.06, 1, 9))**.6*np.clip(.75+.9*r2.normal(0, .35, 9), .2, 1.4); sd3 = np.array([td[j_, 1], -td[j_, 0], 0.]); sd3 /= np.linalg.norm(sd3)+1e-9; put(_pillow(C3, np.repeat(sd3[None], 9, 0), (.013+.05*tl[j_])*k3*r2.uniform(.6, 1.2), (.008+.030*tl[j_])*k3*snow, .5, 5).reshape(-1, 3), grid(9, 5), 2)
                continue
            i = np.arange(45).reshape(9, 5); fq = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); put(g.reshape(-1, 3), fq[keep[:-1]].reshape(-1, 4), 2)
    t = np.linspace(0, 1, 14); an = np.linspace(0, 2*np.pi, 13)[:-1]; cr = (fat*H*(.22 if hi else .42)*(1-t)**.95*(1-np.exp(-t*14)))[:, None]*(1+.35*r.normal(0, 1, (14, 12))); zc = (zb0+(1-zb0)*t)[:, None]*H-.25*cr; v = np.stack([cr*np.cos(an), cr*np.sin(an), zc], -1).reshape(-1, 3); i = np.arange(14*12).reshape(14, 12); j = np.roll(i, -1, 1); put(v, np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4), 1)
    return np.concatenate(Vv), np.concatenate(Ff), np.concatenate(M)
def tree_mats(dark=1.):
    def bk(n, p): co = n.obj(); g = n.noise(22, 6, .7, .5, co=n.map(co, (1, 1, .25))); n.set(p, "Base Color", n.mix(g, (.016*dark, .013*dark, .011*dark), (.075*dark, .062*dark, .052*dark))); n.set(p, "Normal", n.bump(g, 1., .03))
    return [mat("bark", (.04, .033, .028), .9, spec=.2, build=bk), mat("needle", (.012*dark, .024*dark, .018*dark), .7, spec=.3), mat("tsnow", (.80, .835, .89), .85), mat("needle2", (.020*dark, .036*dark, .024*dark), .55, spec=.35), mat("tsnow2", (.80, .835, .89), .9, build=lambda n, p: n.set(p, "Normal", n.bump(n.noise(70, 5, .7, co=n.obj()), .45, .008)))]
def forest(rects, n, seed=0, clear=None, H=(8, 15), variants=4, snow=1., mats=None, avoid=(), hi=None):
    """rects: [(x0,x1,y0,y1)] 안에 나무 n그루. hi(x, y)가 참인 자리는 바늘잎까지 있는 나무 (배치는 같음)"""
    mh_ = {}
    def fine(k):
        if k not in mh_: v, f, mi = conifer(seed*10+k+1, 11., snow, hi=True); d = mh_[k] = mesh_data(f"treehi{k}", v, f, [m[0], m[3], m[4]], False, midx=mi); q = (mi != 1); d.polygons.foreach_set("use_smooth", q)
        return mh_[k]
    m = mats or tree_mats(); rng = np.random.default_rng(seed); me = []
    for k in range(0 if hi is True else variants): v, f, mi = conifer(seed*10+k+1, 11., snow); d = mesh_data(f"tree{k}", v, f, m[:3], False, midx=mi); me.append(d)
    A = np.array([(b-a)*(d-c) for a, b, c, d in rects], float); out = []; tries = 0
    while len(out) < n and tries < n*30:
        tries += 1; a, b, c, d = rects[rng.choice(len(rects), p=A/A.sum())]; x, y = rng.uniform(a, b), rng.uniform(c, d); h = rng.uniform(*H)
        if clear and clear(x, y): continue
        if any((x-q[0])**2+(y-q[1])**2 < (1.1+.05*h)**2 for q in out[-400:]) or any((x-q[0])**2+(y-q[1])**2 < q[2]**2 for q in avoid): continue
        out.append((x, y)); s = h/11.; k = rng.integers(variants); obj("t", fine(k) if hi is True or (hi and hi(x, y)) else me[k], (x, y, -.05), (rng.normal(0, .018), rng.normal(0, .018), rng.uniform(0, 6.28)), (s*rng.uniform(.85, 1.1), s*rng.uniform(.85, 1.1), s))
    return out
def surround(n=900, seed=0, **k):
    """들판을 둘러싼 숲"""
    def clr(x, y): return (abs(x) < 38+6*math.sin(y*.11)+3*math.sin(y*.37+1) and -14 < y < FOREST+1.2*math.sin(x*.5)+.8*math.sin(x*1.3)) or (abs(x) < 1.1 and FOREST-2 < y < FOREST+9)
    return forest([(-75, 75, 68, 118), (-75, -32, -30, 70), (32, 75, -30, 70), (-75, 75, -45, -12)], n, seed, clr, **k)
# ------------------------------------------------------------ 널빤지, 오두막
def planks(name, o, u, v, W, H, m, pw=.16, th=.022, gap=.004, seed=0, holes=(), lens=(1.6, 3.4), parent=None, cham=.004, run=True):
    """o에서 u방향으로 긴 널을 v방향으로 쌓음. holes: [(u0,u1,v0,v1)] 구멍. 법선 = u x v"""
    u = V(*u); v = V(*v); n = np.cross(u, v); rng = np.random.default_rng(seed); Vv, Ff, T, UV, off = [], [], [], [], 0; k = 0; y = 0
    while y < H-1e-6:
        h = min(pw*(1 if pw < .12 else rng.uniform(.88, 1.1)), H-y); h = H-y if H-y-h < pw*.35 else h; cuts = [0.]
        while cuts[-1] < W: cuts.append(min(W, cuts[-1]+rng.uniform(*lens)))
        segs = []
        for a, b in zip(cuts[:-1], cuts[1:]):
            q = [(a, b)]
            for (a0, a1, b0, b1) in holes:
                if y+h*.5 > b0 and y+h*.5 < b1: q = [z for (c, d) in q for z in ((c, min(d, a0)), (max(c, a1), d)) if z[1]-z[0] > .01]
            segs += q
        for a, b in segs:
            t = rng.random(); g = gap*.5; c = cham; pr = [(g, 0), (g, th-c), (g+c, th), (h-g-c, th), (h-g, th-c), (h-g, 0)]; dz = rng.normal(0, .0012); e = [a+g, b-g]
            P = [V(*o)+u*x+v*(y+p[0])+n*(p[1]+dz) for x in e for p in pr]; i = np.arange(6)+off; F_ = [[i[j], i[j]+6, i[(j+1) % 6]+6, i[(j+1) % 6]] for j in range(6)]+[list(i[::-1]), list(i+6)]; Vv += P; Ff += [q[::-1] for q in F_]; T += [t]*12; UV += [(x+t*40, y+p[0]+t*13) for x in e for p in pr]; off += 12
        y += h; k += 1
    return mesh(name, np.array(Vv), Ff, m, smooth=False, uv=np.array(UV), attrs={"tone": T}, parent=parent)
FASTWOOD = os.path.exists(f"{SP}/tex/wood.exr") and not os.environ.get("SLOWWOOD")
def wood(name, dark=(.030, .019, .012), lite=(.14, .088, .050), rough=.62, wear=.3, frost=0.):
    def b(n, p):
        co = n.uv(); t = n("ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]
        if FASTWOOD: q = n("ShaderNodeSeparateColor", {"Color": n.img(f"{SP}/tex/wood.exr", n.map(co, (1/8., 1/2., 1)), "REPEAT", True).outputs[0]}).outputs; g, v = q[0], q[1]                    # tile.py에서 구운 같은 무늬
        else: g = n.noise(1., 6, .62, 1.2, co=n.map(co, (2.2, 46, 1))); f = n.noise(1., 4, .7, co=n.map(co, (14, 260, 1))); kn = n.noise(1., 2, .5, co=n.map(co, (1.1, 9, 1))); v = n.math("ADD", n.math("MULTIPLY", g, .62), n.math("ADD", n.math("MULTIPLY", f, .22), n.math("MULTIPLY", kn, .26)))
        c = n.ramp(v, [(.36, dark), (.56, tuple((a+b_)/2 for a, b_ in zip(dark, lite))), (.72, lite)]); c = n.mix(1., c, n.ramp(t, [(0, .55), (1, 1.25)]), "MULTIPLY"); gr = n.noise(3.2, 4, .6, co=n.obj()); c = n.mix(n.math("MULTIPLY", n.ramp(gr, [(.45, 0.), (.75, 1.)]), wear), c, tuple(a*.5 for a in dark))
        if frost: fr = n.math("MULTIPLY", n.ramp(n.noise(5, 6, .75, co=n.obj()), [(.48, 0.), (.68, 1.)]), frost); c = n.mix(fr, c, (.6, .66, .74))
        n.set(p, "Base Color", c); n.set(p, "Roughness", n.math("ADD", rough-.1, n.math("MULTIPLY", g, .25))); n.set(p, "Normal", n.bump(v, .55, .004))
    return mat(name, lite, rough, spec=.35, build=b)
def iron(name="iron", col=(.035, .035, .038), rough=.45):
    def b(n, p): g = n.noise(38, 5, .65, co=n.obj()); n.set(p, "Base Color", n.mix(n.ramp(g, [(.45, 0.), (.72, 1.)]), col, (.085, .042, .022))); n.set(p, "Roughness", n.math("ADD", rough-.12, n.math("MULTIPLY", g, .4))); n.set(p, "Normal", n.bump(g, .3, .002))
    return mat(name, col, rough, .85, build=b)
DOOR = (-.46, .46, 2.02); WIN = (1.10, 2.30, .92, 1.92); FLOOR = .10
def door(ang=0., m=None, ir=None, bolt=0., outer=None):
    """문짝: 경첩 x=-.46, 안쪽(-Y)으로 열림. ang>0 열림. bolt 0=풀림 1=잠김"""
    r = obj("door", None, (-.46, .0, FLOOR), (0, 0, -math.radians(ang))); W = .92; H = 1.915; planks("dleaf", (W, -.055, .004), (0, 0, 1), (-1, 0, 0), H, W, m, .15, .045, .003, 5, lens=(9, 10), parent=r); box("dbk", (W/2, -.022, H/2+.004), (W/2-.004, .010, H/2-.004), mat("dk4", (.010, .007, .005), .9), bevel=0, parent=r)
    for z in (.22, 1.62): planks("dbr", (.05, -.055, z), (1, 0, 0), (0, 0, 1), .82, .13, m, .13, .026, .0, 6, lens=(9, 10), parent=r).rotation_euler = (0, 0, 0)
    for o in r.children:
        if o.name.startswith("dbr"): o.location = (0, 0, 0)
    for z in (.285, 1.685): box("hinge", (.20, -.086, z), (.22, .004, .02), ir, parent=r)
    bz = 1.02; cyl("bolt", (.60+bolt*.17, -.108, bz), (.90+bolt*.17-.02, -.108, bz), .0095, ir, 16, parent=r); cyl("knob", (.70+bolt*.17, -.108, bz), (.70+bolt*.17, -.150, bz), .007, ir, 12, parent=r); sphere("kn", (.70+bolt*.17, -.155, bz), .012, ir, 16, parent=r)
    for x in (.635, .845): box("brk", (x, -.098, bz), (.012, .022, .022), ir, parent=r)
    box("plate", (.74, -.060, bz), (.15, .003, .035), ir, parent=r); cyl("hnd", (.80, -.10, .86), (.80, -.10, .96), .008, ir, 12, parent=r); [cyl("hs", (.80, -.055, z), (.80, -.10, z), .006, ir, 10, parent=r) for z in (.86, .96)]
    cyl("hndo", (.80, .055, .84), (.80, .055, .98), .009, ir, 12, parent=r); [cyl("hso", (.80, .0, z), (.80, .055, z), .007, ir, 10, parent=r) for z in (.84, .98)]; r["b0"] = bolt; return r
def set_door(r, ang, bolt):
    r.rotation_euler = (0, 0, -math.radians(ang)); d = (bolt-r["b0"])*.17
    for o in r.children:
        if o.name.split(".")[0] in ("bolt", "knob", "kn"): o.location.x = (o.get("x0") if "x0" in o else o.location.x)+d; o["x0"] = o.location.x-d
def glass_mat(rough=0., dirt=.0, refl=1.):
    m = bpy.data.materials.new("glass"); m.use_nodes = True; n = N(m); n.n.clear(); g = n("ShaderNodeBsdfGlossy", {"Color": (.9, .95, 1), "Roughness": .02}); t = n("ShaderNodeBsdfTransparent", {"Color": (.93, .96, .97)}); f = n("ShaderNodeFresnel", {"IOR": 1.5}); mx = n("ShaderNodeMixShader", {0: n.math("MULTIPLY", f, 1.8*refl, clamp=True), 1: t, 2: g}); d = n("ShaderNodeBsdfDiffuse", {"Color": (.75, .82, .9)}); co = n.uv()
    e = n("ShaderNodeVectorMath", {0: co, 1: (.5, .5, 0)}, operation="SUBTRACT").outputs[0]; e = n("ShaderNodeSeparateXYZ", {0: n("ShaderNodeVectorMath", {0: e}, operation="ABSOLUTE").outputs[0]}); ed = n.math("MAXIMUM", e.outputs[0], e.outputs[1]); fr = n.ramp(n.math("ADD", n.math("MULTIPLY", ed, 1.25), n.math("MULTIPLY", n.noise(9, 7, .8, .8, co=co), .42)), [(.72, 0.), (.90, 1.)]); m2 = n("ShaderNodeMixShader", {0: n.math("MULTIPLY", fr, dirt), 1: mx.outputs[0], 2: d}); o = n("ShaderNodeOutputMaterial"); n.l.new(m2.outputs[0], o.inputs[0]); return m
def window(wd, gl=None, cross=True):
    x0, x1, z0, z1 = WIN; cx, cz = (x0+x1)/2, (z0+z1)/2; t = .028
    for c, h in (((cx, -.05, z0), ((x1-x0)/2+t, .09, t)), ((cx, -.05, z1), ((x1-x0)/2+t, .09, t)), ((x0, -.05, cz), (t, .09, (z1-z0)/2-t)), ((x1, -.05, cz), (t, .09, (z1-z0)/2-t))): box("wf", c, h, wd)      # 모서리에서 면이 겹치면 까만 얼룩이 됨
    if cross: box("wm", (x0+(x1-x0)*.62, -.03, cz), (.014, .018, (z1-z0)/2), wd); box("wm2", (cx, -.03, z0+(z1-z0)*.74), ((x1-x0)/2, .015, .012), wd)
    box("sill", (cx, -.16, z0-.012), ((x1-x0)/2+.06, .07, .014), wd)
    if gl: plane("glass", (cx, -.025, cz), (x1-x0)/2, (z1-z0)/2, gl, (math.radians(90), 0, 0))
CX0, CX1, CY, CH = -2.6, 3.0, -3.9, 2.46
def logs(m, hol, r=.118):
    """통나무 벽 (앞, 옆, 뒤). hol: 앞벽 구멍 [(x0,x1,z0,z1)]"""
    rng = np.random.default_rng(3); it = []; n = int((CH+.15)/(r*1.86)); e = .26
    def lg(a, b): a = np.array(a, float); b = np.array(b, float); k = max(3, int(np.linalg.norm(b-a)/.35)); t = np.linspace(0, 1, k)[:, None]; p = a+(b-a)*t+rng.normal(0, .004, (k, 3)); it.append((p, r*(1+rng.normal(0, .02))*(1+rng.normal(0, .012, k))))
    for i in range(n):
        z = r*.6+i*r*1.86; q = [(CX0-e, CX1+e)]
        for a0, a1, b0, b1 in hol:
            if b0 < z < b1+.03: q = [c for (c0, c1) in q for c in ((c0, min(c1, a0)), (max(c0, a1), c1)) if c[1]-c[0] > .02]
        for a, b in q: lg((a, 0, z), (b, 0, z))
        lg((CX0-e, CY, z), (CX1+e, CY, z)); [lg((x, CY-e, z+r*.93), (x, e, z+r*.93)) for x in (CX0, CX1)]
    Vv, Ff, T, UV, FU, off = [], [], [], [], [], 0
    for p, rr in it:
        v, f = tube(p, rr, 16); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); t = rng.random(); u = np.repeat(L, 16)+t*40; w = np.tile(np.abs(np.linspace(-1, 1, 16, endpoint=False))*.37, len(p))+t*13; Vv.append(v); Ff += [[a+off for a in q] for q in f]; T += [t]*len(v); UV.append(np.stack([u, w], 1)); off += len(v)
    return mesh("logs", np.concatenate(Vv), Ff, m, uv=np.concatenate(UV), attrs={"tone": T})
def cabin_out(ang=0., wd=None, ir=None, gl=None, snow=None, glow=None, bolt=0.):
    """바깥에서 본 오두막"""
    wd = wd or wood("wout", (.018, .014, .012), (.085, .066, .052), .75, .5, .22); ir = ir or iron(); snow = snow or snow_mat(); D0, D1, DH = DOOR; hol = [(D0-CX0-.06, D1-CX0+.06, 0, DH+.02), (WIN[0]-CX0, WIN[1]-CX0, WIN[2]+.05, WIN[3]+.05)]
    logs(wd, [(a+CX0, b+CX0, c, d) for a, b, c, d in hol]); box("inback", (.2, CY+.05, 1.2), (2.7, .03, 1.3), mat("dk", (.012, .009, .007), .9)); box("infl", (.2, CY/2, FLOOR-.06), (2.7, 1.9, .03), mat("dk2", (.03, .02, .014), .9)); box("incl", (.2, CY/2, CH), (2.7, 1.9, .02), mat("dk3", (.012, .009, .007), .9))
    bx = [(CX0-.4, .10, -.5), (DOOR[0]-.10, .10, -.5)], [(DOOR[1]+.10, .10, -.5), (CX1+.4, .10, -.5)]
    for k_, (a, b_) in enumerate(bx):                                              # 벽에 밀려 쌓인 눈
        xs = np.linspace(a[0], b_[0], 80); t_ = np.linspace(0, 1, 14); X, T_ = np.meshgrid(xs, t_); hh = (.26+.10*fnoise(X, 0*X, .9, 21+k_, 2)); ed = np.minimum(X-a[0], b_[0]-X); e_ = np.clip(ed/.62, 0, 1); e_ = e_*e_*(3-2*e_); Y = .06+T_*.95; Z = hh*e_*(1-T_)**2.0+.02*fnoise(X, Y, 3., 22, 2)*(1-T_)*e_-.05*T_**3-.07*np.clip(1-ed/.30, 0, 1)**2; i = np.arange(80*14).reshape(14, 80); mesh("drift", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), snow, sub=1)
    for x in (D0-.05, D1+.05): box("jamb", (x, .0, FLOOR+DH/2-.16), (.045, .065, DH/2+.14), wd)
    box("lint", (0, .0, DH+.03), (.56, .07, .05), wd); box("thr", (0, .015, FLOOR-.12), (.50, .075, .12), wd); door(ang, wd, ir, bolt); window(wd, gl)
    pit = 1.15; mid = (CY)/2; ov = .62; X0, X1 = CX0-.45, CX1+.45                     # 용마루가 X축: 앞뒤로 내려오는 지붕
    for s_ in (1, -1):
        y1 = ov if s_ > 0 else CY-ov; z1 = CH-.10; a = np.array([X0, y1, z1]); run_ = mid-y1; sl = np.array([0, run_, pit+.35]); L = np.linalg.norm(sl); sl = sl/L; planks("roof", (X0, y1, z1) if s_ > 0 else (X1, y1, z1), (1, 0, 0) if s_ > 0 else (-1, 0, 0), sl, X1-X0, L, wd, .22, .03, .003, 7+s_)
        n_, k_ = 90, 40; U, Q = np.meshgrid(np.linspace(0, 1, n_), np.linspace(0, 1, k_)); nr = np.cross(sl, (1, 0, 0) if s_ > 0 else (-1, 0, 0)); nr = nr*np.sign(nr[2]); e = np.minimum(np.minimum(U, 1-U)*(X1-X0)/.22, Q*L/.26); th = .30*np.sqrt(np.clip(1-(1-np.clip(e, 0, 1))**2, 0, 1))+.03*fnoise(U*6, Q*3, 1., 9+s_)*np.clip(e, 0, 1); px = (X0+U*(X1-X0)) if s_ > 0 else (X1-U*(X1-X0)); ov2 = .10*(1-np.clip(e, 0, 1)); P = np.stack([px, y1+sl[1]*Q*L, z1+sl[2]*Q*L], -1)+nr*(.03+th)[..., None]; P[0] = np.stack([px[0], np.full(n_, y1+.02*s_), np.full(n_, z1+.03)], -1); i = np.arange(n_*k_).reshape(k_, n_); mesh("rsnow", P.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), snow, sub=1)
    # 용마루: 두 면의 눈이 만나는 자리를 둥글게 이어 줌 (용마루를 중심으로 한 원호라 양쪽 면과 매끈하게 이어짐)
    U = np.linspace(0, 1, 90); e = np.clip(np.minimum(U, 1-U)*(X1-X0)/.22, 0, 1); rd = .30*np.sqrt(1-(1-e)**2); t0, t1 = rd+.03*fnoise(U*6, 0*U+3, 1., 10)*e, rd+.03*fnoise((1-U)*6, 0*U+3, 1., 8)*e
    run_ = mid-ov; an = math.atan2(-run_, pit+.35); A = np.linspace(-1, 1, 13)[:, None]; w = (A+1)/2; r_ = .032+t0*(1-w)+t1*w; th_ = an*0+A*(math.pi/2-an); P = np.stack([np.broadcast_to(X0+U*(X1-X0), r_.shape), mid-r_*np.sin(th_), CH-.10+pit+.35+r_*np.cos(th_)], -1); i = np.arange(13*90).reshape(13, 90); mesh("ridge", P.reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), snow)
    ic = mat("ice", (.8, .9, 1), .05, trans=.9, spec=.5); rng = np.random.default_rng(8); it = []
    for x in np.arange(X0+.1, X1, .07):
        if rng.random() < .75: l = rng.uniform(.03, .10)+.22*max(0, rng.normal(0, .55)); y = ov-.01+rng.uniform(-.01, .01); it.append((np.array([[x, y, CH-.09], [x, y, CH-.10-l*.5], [x+rng.normal(0, .003), y, CH-.10-l]]), np.array([.012+l*.03, .008+l*.012, .0015])))
    tubes("icicles", it, ic, 7)
    return wd, ir
def lamp_pole(pos=(3.3, 8., 3.75), power=420., col=(.80, .94, 1.), m=None, on=True, size=.05):
    m = m or iron(); x, y, z = pos; cyl("pole", (x+.35, y, -.3), (x+.35, y, z+.25), .038, m, 16); cyl("arm", (x+.35, y, z+.20), (x, y, z+.16), .016, m, 12); lathe("shade", [(.02, .16), (.05, .15), (.07, .10), (.19, .03), (.20, .02), (.185, .03), (.06, .09), (.01, .09)], m, (x, y, z)); sphere("bulb", (x, y, z+.035), .04, emat("bulbm", col, 60. if on else .02), 16).visible_shadow = False
    if on: light("SPOT", (x, y, z), power, col, size, (x, y, 0), spot_size=math.radians(150), spot_blend=.35)
    return pos
def screen_box(pos, m=None):
    """기온 관측용 백엽상"""
    w = m or mat("wpaint", (.62, .64, .66), .6); x, y = pos; r = obj("scr", None, (x, y, 0), (0, 0, .3)); [box("lg", (a*.26, b*.24, .55), (.022, .022, .6), w, parent=r) for a in (-1, 1) for b in (-1, 1)]
    for k in range(13):
        z = 1.18+k*.042
        for a, b, q in ((0, .27, 0), (0, -.27, 0), (.29, 0, 1), (-.29, 0, 1)): box("lv", (a, b, z), (.29, .02, .004) if not q else (.02, .27, .004), w, (math.radians(35 if b > 0 else -35), 0, 0) if not q else (0, math.radians(35 if a < 0 else -35), 0), parent=r, bevel=0)
    box("rf", (0, 0, 1.76), (.36, .34, .016), w, parent=r); lathe("cap", [(.001, .10), (.2, .085), (.33, .03), (.36, 0)], mat("ss", (.8, .84, .9), .8), (0, 0, 1.775), parent=r); return r
