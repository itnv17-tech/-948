"""사람 만들기: 몸 + 눈 + 머리 + 옷. 포즈를 바꾸면 모든 파트가 함께 따라온다."""
from kit import *
import mh, glob
from mathutils.bvhtree import BVHTree
D = mh.MHD
def strands(name, P, r, mat_, parent=None):
    """P: (가닥, 점, 3), r: 굵기(점별 비율 포함)"""
    n, k, _ = P.shape; c = bpy.data.hair_curves.new(name); c.add_curves([k]*n); c.points.foreach_set("position", P.astype(np.float32).ravel()); R = np.broadcast_to(np.asarray(r, np.float32), (n, k)); c.points.foreach_set("radius", np.ascontiguousarray(R).ravel()); c.materials.append(mat_); o = bpy.data.objects.new(name, c); link(o)
    if parent: o.parent = parent
    bpy.context.scene.cycles_curves.shape = "RIBBONS"; bpy.context.scene.cycles_curves.subdivisions = 2; return o
def hair_mat(name="hair", col=(.012, .008, .006), rough=.32, rand=.25, coat=.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = N(m); n.n.clear(); b = n("ShaderNodeBsdfHairPrincipled", parametrization="COLOR"); n.set(b, "Color", col); n.set(b, "Roughness", rough); n.set(b, "Radial Roughness", .45); n.set(b, "Random Color", rand) if "Random Color" in b.inputs else None; o = n("ShaderNodeOutputMaterial"); n.l.new(b.outputs[0], o.inputs[0]); return m
def comb(B, n=26000, seed=1, hood=False, loose=70):
    """두피에서 자라 뒤통수의 묶음으로 빗어 넘긴 머리카락"""
    rng = np.random.default_rng(seed); v, f, *_ = B.part(); e = (B.at("eye.L")+B.at("eye.R"))/2; sk = v[(np.abs(v[:, 2]-e[2]-.01) < .03) & (np.abs(v[:, 0]) < .03)][:, 1].max(); hk = (sk-e[1])/.182; c = e+V(0, .098, .032)*hk; hd = v[:, 2] > B.at("neck02")[2]; fk = hd[f].all(1); tri = np.concatenate([f[fk][:, [0, 1, 2]], f[fk][:, [0, 2, 3]]]); bvh = BVHTree.FromPolygons(v.tolist(), tri.tolist())
    A = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]]); a = np.linalg.norm(A, axis=1); G = 5200; t = rng.choice(len(tri), 60000, p=a/a.sum()); u = rng.random((60000, 2)); fl = u.sum(1) > 1; u[fl] = 1-u[fl]; p = v[tri[t, 0]]+(v[tri[t, 1]]-v[tri[t, 0]])*u[:, :1]+(v[tri[t, 2]]-v[tri[t, 0]])*u[:, 1:]
    d = p-c; az = np.degrees(np.abs(np.arctan2(d[:, 0], -d[:, 1]))); el = np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1]))); line = np.interp(az, [0, 25, 45, 62, 74, 88, 100, 125, 180], [21, 21, 18, 6, -11, -26, -17, -36, -48])+rng.normal(0, 1.6, len(p)); out = np.linalg.norm(d, axis=1) > .05
    p = p[(el > line) & out][:G]; bp = c+V(0, .106, -.034)*hk; K = 34; P = np.zeros((len(p), K, 3)); lift0 = rng.uniform(.001, .008, len(p)); P[:, 0] = p; q = p.copy(); L = np.linalg.norm(bp-p, axis=1)*1.22; st = L/(K-1)
    for k in range(1, K):
        g = bp-q; dist = np.linalg.norm(g, axis=1, keepdims=True); g /= dist+1e-6; up = (q-c)/np.linalg.norm(q-c, axis=1, keepdims=True); tn = g-(g*up).sum(1, keepdims=True)*up*(dist > .05); tn /= np.linalg.norm(tn, axis=1, keepdims=True)+1e-9; q = q+tn*np.minimum(st, dist[:, 0]*.9)[:, None]
        r_ = q-c; ra = np.linalg.norm(r_, axis=1); r_ /= ra[:, None]; lf = .0015+lift0*(1-.4*k/K)+.007*math.sin(math.pi*min(1, k/K*1.1))
        for i in range(len(q)):
            if dist[i, 0] < .04: continue
            h = bvh.ray_cast(c.tolist(), r_[i].tolist())[0]
            if h is not None: q[i] = c+r_[i]*(np.linalg.norm(np.array(h)-c)+lf[i])
        P[:, k] = q
    m = max(1, n//len(p)); ch = np.repeat(P, m, 0); off = rng.normal(0, .0021, (len(ch), 1, 3))*np.linspace(1, .8, K)[None, :, None]; wob = rng.normal(0, .0009, (len(ch), 1, 3))*np.sin(np.linspace(0, 9, K)+rng.uniform(0, 6, (len(ch), 1)))[..., None]; ch = ch+off+wob; ch[:, 0] = np.repeat(P[:, 0], m, 0)+off[:, 0]*.9; al = [ch]
    if hood:                                                                   # 모자 속: 이마 쪽 머리만
        fr = ch[:, 0, 1] < c[1]-.02; q = ch[fr][:, :13]; t_ = np.linspace(0, 12, K); i0 = np.minimum(t_.astype(int), 11); w = (t_-i0)[None, :, None]; al = [q[:, i0]*(1-w)+q[:, i0+1]*w]; loose = 170; bun = False
    else: bun = True
    # 묶은 머리(번)
    nb = 5200 if bun else 8; ph = rng.uniform(0, 2*np.pi, nb); rr = rng.uniform(.4, 1, nb)**.6; th = rng.uniform(0, 2*np.pi, nb); s_ = np.linspace(0, 2.6, K); bc = bp+V(0, .012, -.004); X = []
    R1 = .021; R2 = .019*rr; ang = ph[:, None]+s_[None]*1.6; tw = th[:, None]+s_[None]*1.1; cx = np.cos(ang)*(R1+R2[:, None]*np.cos(tw)); cz = np.sin(ang)*(R1+R2[:, None]*np.cos(tw))*1.05; cy = R2[:, None]*np.sin(tw)*1.15; al.append(np.stack([cx, cy, cz], -1)+bc)
    # 흘러내린 잔머리
    sd = rng.choice([-1, 1], loose, p=(.36, .64) if hood else (.5, .5)); az_ = np.radians(rng.uniform(40, 80, loose) if not hood else np.where(rng.random(loose) < .75, rng.normal(58, 7, loose), rng.uniform(25, 75, loose))); st_ = np.stack([np.sin(az_)*sd*.078, -np.cos(az_)*.098, rng.uniform(.03, .062, loose)], 1)*[1.02, hk, hk]+c; ln = rng.uniform(.09, .21, loose) if not hood else rng.uniform(.10, .19, loose); s1 = np.linspace(0, 1, K); pts = st_[:, None]+np.stack([sd[:, None]*(.016*np.sin(s1*2.3)[None]+rng.normal(0, .006, (loose, 1))*s1[None]), -.016*np.sin(s1*3)[None]+rng.normal(-.004, .012, (loose, 1))*s1[None], -ln[:, None]*s1[None]**1.05+.012*np.sin(s1*3.1)[None]], -1)+rng.normal(0, .0016, (loose, 1, 3))*np.sin(s1*11)[None, :, None]; al.append(pts)
    # 잔털
    nf = 900; b = (ch if bun else al[0])[rng.integers(0, len(ch if bun else al[0]), nf)].copy(); r_ = b-c; r_ /= np.linalg.norm(r_, axis=2, keepdims=True); b += r_*(rng.uniform(.002, .016, (nf, 1, 1))*np.sin(np.linspace(0, 1, K)*rng.uniform(1, 5, (nf, 1)))[..., None]); al.append(b)
    return np.concatenate(al), c
def brows(B, ex=None, n=350, seed=4):
    """눈썹: 눈썹뼈 위에 심은 털 가닥. 표정에 따라 뿌리가 움직임 (겁에 질리면 안쪽 끝이 솟고 서로 다가감) -> add()에 넣을 (정점, 면, uv, 면uv, 가중치)"""
    ex = ex or {}; g = lambda k: ex.get(f"{mh.E_}eyebrows-left-{k}", 0.); inr, up, dn = g("inner-up"), g("up"), g("down"); v, f = B.part()[:2]; e = (B.at("eye.L")+B.at("eye.R"))/2; k = abs(B.at("eye.L")[0])/.0275; hd = (v[:, 2] > e[2]-.10)[f].all(1); tri = np.concatenate([f[hd][:, [0, 1, 2]], f[hd][:, [0, 2, 3]]]); bvh = BVHTree.FromPolygons(v.tolist(), tri.tolist()); r = np.random.default_rng(seed); K = 5; VV = []; FF = []
    S = [0, .25, .5, .7, .85, 1.]; I = lambda q, y: np.interp(q, S, y)
    for sd in (1, -1):
        q = r.beta(1.22, 1.4, n); t = np.clip(r.normal(0, .52, n), -1, 1); X = I(q, [11.5, 21, 31, 39, 46, 52.5])+r.normal(0, 1.5, n)*np.clip(1-q/.3, 0, 1); Z = I(q, [13., 15.4, 17.4, 17.9, 15.8, 11.6])+t*I(q, [3.3, 3.6, 3.2, 2.7, 2.0, .7])
        w = np.clip(1-q/.62, 0, 1)**1.25; Z = Z+inr*7.2*w+up*5.5*(.65+.35*np.sin(np.pi*q))-dn*4.5*(1-.5*q); X = X-(inr*1.7+dn*1.8)*np.clip(1-q/.5, 0, 1)
        a = I(q, [78, 40, 18, 2, -14, -26])-t*15+r.normal(0, 7, n)+inr*8*w; L = I(q, [7., 8.6, 8., 7., 5.8, 4.2])*r.uniform(.7, 1.15, n)
        P = np.zeros((n, K, 3)); x, z = X.copy(), Z.copy()
        for j in range(K):
            if j: b = np.radians(a-14*(j-1)/(K-2)); x = x+np.cos(b)*L/(K-1); z = z+np.sin(b)*L/(K-1)
            u = j/(K-1)
            for i in range(n):
                h, nr, *_ = bvh.ray_cast((sd*x[i]*.001*k, -1., e[2]+z[i]*.001*k), (0, 1, 0)); nr = np.array(nr); nr = nr if nr[1] < 0 else -nr; P[i, j] = np.array(h)+nr*.001*k*(.10+.55*math.sin(math.pi*min(1, u*.85)))
        rad = .000062*k*np.array([1, 1, .85, .6, .15])[None]*r.uniform(.75, 1.2, (n, 1))*I(q, [.72, .98, .92, .80, .70, .55])[:, None]; d = np.gradient(P, axis=1); d /= np.linalg.norm(d, axis=2, keepdims=True)+1e-9; a1 = np.cross(d, V(0, 1, 0)); a1 /= np.linalg.norm(a1, axis=2, keepdims=True)+1e-9; a2 = np.cross(d, a1); ph = np.arange(3)*2*np.pi/3; T_ = P[:, :, None]+rad[..., None, None]*(np.cos(ph)[None, None, :, None]*a1[:, :, None]+np.sin(ph)[None, None, :, None]*a2[:, :, None]); i0 = np.arange(n*K*3).reshape(n, K, 3)+sum(len(q_) for q_ in VV); i1 = np.roll(i0, -1, 2); VV.append(T_.reshape(-1, 3)); FF.append(np.stack([i0[:, :-1], i1[:, :-1], i1[:, 1:], i0[:, 1:]], -1).reshape(-1, 4))
    v = np.concatenate(VV); W = np.zeros((len(v), B.W.shape[1])); W[:, B.ix["head"]] = 1; return v, np.concatenate(FF), None, None, W
def tex(name, path, rough=.5, cut=True, mul=(1, 1, 1), sheen=0, spec=.5, bump=0, aniso=0, hs=None, nrm=None, deblue=False):
    def b(n, p):
        t = n.img(path, n.uv()); c = t.outputs[0]
        if deblue: r = n("ShaderNodeSeparateColor", {"Color": c}).outputs; c = n.mix(n.math("MULTIPLY", n.math("SUBTRACT", n.math("DIVIDE", r[2], n.math("ADD", r[0], .02)), 1.12), 5., clamp=True), c, n.mix(1., c, (.42, .30, .20), "MULTIPLY"))
        if hs: h = n("ShaderNodeHueSaturation", {"Color": c, "Saturation": hs[0], "Value": hs[1]}); c = h.outputs[0]
        n.set(p, "Base Color", n.mix(1., c, mul, "MULTIPLY"))
        if cut: n.set(p, "Alpha", t.outputs[1])
        if bump: n.set(p, "Normal", n.bump(t.outputs[0], bump, .002))
        if nrm: nm = n("ShaderNodeNormalMap", {"Strength": 1.4, "Color": n.img(nrm, n.uv(), raw=True).outputs[0]}); n.set(p, "Normal", n.bump(n.noise(420, 4, .65, co=n.obj()), .25, .003, nm.outputs[0]))
        if aniso: n.set(p, "Anisotropic", aniso)
    return mat(name, rough=rough, build=b, sheen=sheen, spec=spec)
def skin_mat(tone=(.86, .64, .52), t="young_lightskinned_female_diffuse3", cold=.5, name="skin"):
    def b(n, p):
        t_ = n.img(f"{D}/skins/textures/{t}.png", n.uv()); c = n("ShaderNodeHueSaturation", {"Color": t_.outputs[0], "Saturation": .82, "Value": .95}).outputs[0]; c = n.mix(.55, c, tone, "MULTIPLY"); n.set(p, "Base Color", c)
        g = n.noise(700, 3, .6, co=n.obj()); g2 = n("ShaderNodeTexVoronoi", {"Vector": n.obj(), "Scale": 900.}).outputs[0]; h = n.math("ADD", n.math("MULTIPLY", t_.outputs[0], 1.5), n.math("ADD", n.math("MULTIPLY", g, .3), n.math("MULTIPLY", g2, .35))); n.set(p, "Normal", n.bump(h, .28, .0016)); n.set(p, "Roughness", n.math("ADD", .40, n.math("MULTIPLY", g, .16)))
    return mat(name, sss=.3, sssr=(1, .35, .18), ssss=.011, build=b)
def knit(name, col, scale=240, rough=.95, bands=(), bcol=(.62, .52, .38)):
    """굵은 뜨개 무늬. bands: 목도리 끝의 미색 줄 두 개 (uv.x 구간) - 이 목도리를 알아보게 하는 표시"""
    def b(n, p):
        co = n.uv(); w = n("ShaderNodeTexWave", {"Vector": n.map(co, (scale, scale*.15, 1)), "Scale": 1., "Distortion": 1.2, "Detail": 2.}, wave_type="BANDS", bands_direction="X").outputs[1]; w2 = n("ShaderNodeTexWave", {"Vector": n.map(co, (1, scale*2.2, 1)), "Scale": 1., "Distortion": 2.}, wave_type="BANDS", bands_direction="Y").outputs[1]; z = n.noise(500, 3, .7, co=n.obj()); h = n.math("ADD", n.math("MULTIPLY", w, w2), n.math("MULTIPLY", z, .5))
        c = n.mix(h, tuple(c*.45 for c in col), col)
        if bands:
            u = n.math("ADD", n("ShaderNodeSeparateXYZ", {0: co}).outputs[0], n.math("MULTIPLY", n.math("SUBTRACT", w2, .5), .0012))
            for a, q in bands: c = n.mix(n.math("MULTIPLY", n.math("GREATER_THAN", u, a), n.math("LESS_THAN", u, q)), c, n.mix(h, tuple(x*.45 for x in bcol), bcol))
        n.set(p, "Base Color", c); n.set(p, "Normal", n.bump(h, .8, .004))
    return mat(name, col, rough, sheen=.35, spec=.2, build=b)
class Person:
    """parts: dict(이름 -> (정지 정점, 가중치, 오브젝트)). pose() 후 update()"""
    def __init__(s, targets, outfit="parka", hair="strand", skin=None, hairmul=(.30, .24, .22), eye="brown_eye", scarf=None, root=None, detail=1, gloves=False, hide_head=False):
        s.B = B = mh.Body(targets); s.parts = {}; s.root = root or obj("person", None); s.rigid = {}
        cover = set(); sub = detail
        def add(nm, v, f, uv, fuv, W, m, sub=0, **k): o = mesh(nm, v, f, m, uv=uv, fuv=fuv, sub=sub, parent=s.root, **k); s.parts[nm] = [np.asarray(v, float), W, o]; return o
        s.add = add
        v, f, uv, fuv, W, u = B.part(); hd = B.W[u][:, [B.ix[n] for n in B.names if n.startswith(("head", "neck", "jaw", "oris", "levator", "orbic", "ocul", "tempor", "risor", "special", "tongue", "eye"))]].sum(1); hn = B.W[u][:, [B.ix[n] for n in B.names if n.startswith(("wrist", "finger", "metacarpal"))]].sum(1)
        keep = np.ones(len(u), bool)
        if outfit: keep = (hd > .02) | (v[:, 2] > B.at("neck01")[2]-.05) | (hn > .5)
        if gloves: keep &= hn < .5
        if gloves:
            gf = (hn > .40)[f].all(1); n_ = np.zeros_like(v); t_ = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
            for i in range(f.shape[1]): np.add.at(n_, f[:, i], t_)
            n_ /= np.linalg.norm(n_, axis=1, keepdims=True)+1e-9; add("glove", v+n_*.0022, f[gf], uv, fuv[gf], W, knit("mitt", (.40, .030, .024), 420, 1.), 1)
        if hide_head: keep &= v[:, 2] < B.at("neck01")[2]+.01
        fk = keep[f].all(1); s.skin = skin or skin_mat(); add("body", v, f[fk], uv, fuv[fk], W, s.skin, 1)
        if not hide_head:
            a = B.fit("eyes/high-poly", "high-poly"); add("eyes", *a[:5], tex("eye", f"{D}/eyes/materials/{eye}.png", .04, True, (.75, .72, .70), spec=.6), 1)
            add("brow", *brows(B, targets), mat("brow", (.022, .015, .012), .55, spec=.3))
            for fo, nm, m in (("eyelashes/eyelashes02", "eyelashes02", (.1, .08, .08)),): add(nm, *B.fit(fo, nm)[:5], tex(nm, f"{D}/{fo}/{nm}.png", .6, True, m))
            add("teeth", *B.fit("teeth/teeth_base", "teeth_base")[:5], mat("teeth", (.55, .50, .43), .25))
            if hair == "strand": H, s.hc = comb(B, hood=outfit == "hood"); k = H.shape[1]; o = strands("hair", H, .000055*np.linspace(1, .55, k)[None], hair_mat(), s.root); s.rigid["hair"] = ("head", o)
            elif hair:
                p = glob.glob(f"{D}/hair/{hair}/*diffuse*.png")[0]; add("hair", *B.fit(f"hair/{hair}", hair)[:5], tex("hair", p, .38, True, hairmul, spec=.45, bump=.5, aniso=.6, hs=(.55, .8)))
        if outfit: getattr(s, "wear_"+outfit)()
        if scarf is not None: s.scarf(scarf)
        if scarf is not None and outfit == "hood": s.backtail(scarf)
    def update(s):
        for nm, (v, W, o) in s.parts.items(): o.data.vertices.foreach_set("co", s.B.skin(v, W).astype(np.float32).ravel()); o.data.update()
        for nm, (b, o) in s.rigid.items(): i = s.B.ix[b]; m = np.eye(4); m[:3, :3] = s.B.M[i]; m[:3, 3] = s.B.t[i]; o.matrix_basis = Matrix(m.tolist())
        return s
    def pose(s, d, move=(0, 0, 0)): s.B.pose(d, move); return s
    def _suit(s, nm, fo, split, inflate_top, mats, relax=0):
        """기성복 메시를 상의/하의로 나눠 부풀림"""
        v, f, uv, fuv, W = s.B.fit(f"clothes/{fo}", nm); N_ = np.zeros_like(v); t = np.cross(v[f[:, 1]]-v[f[:, 0]], v[f[:, 2]]-v[f[:, 0]])
        for i in range(4): np.add.at(N_, f[:, i], t)
        # uv 이음매로 갈라진 정점의 법선도 이어 줌
        key = np.round(v, 5); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel(); acc = np.zeros((inv.max()+1, 3)); np.add.at(acc, inv, N_); N_ = acc[inv]; N_ /= np.linalg.norm(N_, axis=1, keepdims=True)+1e-9; return v, f, uv, fuv, W, N_
    def wear_hood(s): s.wear_parka(hood=True)
    def wear_parka(s, infl=.014, hood=False):
        B = s.B; nm = "male_casualsuit05"; v, f, uv, fuv, W, Nn = s._suit(nm, nm, None, 0, None); img = f"{D}/clothes/{nm}/{nm}_diffuse.png"; nrm = f"{D}/clothes/{nm}/{nm}_normal.png"
        hip = B.at("upperleg01.L")[2]; leg = W[:, [B.ix[n] for n in B.names if n.startswith(("upperleg", "lowerleg", "foot"))]].sum(1); up = np.clip((v[:, 2]-hip+.10)/.05, 0, 1)*(leg < .75); s.jv = v
        v2 = v+Nn*(infl*up+.006*(1-up))[:, None]; add = s.add
        # 몸에 붙지 않는 일자 코트 실루엣: 높이별 볼록 껍질까지 밖으로 밀고 밑단을 내림
        ar = W[:, [B.ix[n] for n in B.names if n.startswith(("upperarm", "lowerarm", "wrist", "shoulder"))]].sum(1); tor = up*(ar < .25); wz = B.at("spine04")[2]; ax = np.array([0, B.at("spine04")[1]]); d = v2[:, :2]-ax; an = np.arctan2(d[:, 1], d[:, 0]); rr = np.hypot(d[:, 0], d[:, 1]); nz, na = 26, 48; zz = np.linspace(v2[tor > .5, 2].min(), B.at("spine01")[2], nz); H = np.zeros((nz, na)); A = np.linspace(-np.pi, np.pi, na, endpoint=False)
        for i, z_ in enumerate(zz):
            m = (np.abs(v2[:, 2]-z_) < .035) & (tor > .5)
            if m.sum() < 8: H[i] = H[i-1]; continue
            q = v2[m, :2]-ax; H[i] = (np.cos(A)[:, None]*q[:, 0]+np.sin(A)[:, None]*q[:, 1]).max(1)
        for i in range(nz-2, -1, -1): H[i] = np.maximum(H[i], H[i+1]*(.90 if zz[i] > wz else .985))
        K = np.array([.25, .5, .25])
        for _ in range(3): H = .25*np.roll(H, 1, 1)+.5*H+.25*np.roll(H, -1, 1); H[1:-1] = .25*H[:-2]+.5*H[1:-1]+.25*H[2:]
        fi = np.clip((v2[:, 2]-zz[0])/(zz[-1]-zz[0])*(nz-1), 0, nz-1.001); i0 = fi.astype(int); fa = (an+np.pi)/(2*np.pi)*na; a0 = fa.astype(int) % na; a1 = (a0+1) % na; wa = fa-np.floor(fa); wzf = fi-i0; hr = (H[i0, a0]*(1-wa)+H[i0, a1]*wa)*(1-wzf)+(H[np.minimum(i0+1, nz-1), a0]*(1-wa)+H[np.minimum(i0+1, nz-1), a1]*wa)*wzf
        k = tor*np.clip((B.at("spine01")[2]-v2[:, 2])/.12, 0, 1)*(rr > .55*hr); fold = .006*np.sin(an*7+v2[:, 2]*9)+.004*np.sin(an*13-v2[:, 2]*17); nr = rr+(np.maximum(hr*.99+fold*np.clip((wz-v2[:, 2])/.2+.4, 0, 1), rr)-rr)*k; v2[:, 0] = ax[0]+d[:, 0]/rr*nr; v2[:, 1] = ax[1]+d[:, 1]/rr*nr; dz = np.clip(wz-v2[:, 2], 0, 1)*tor; v2[:, 2] -= dz*.45
        lw = np.clip(dz/.25, 0, 1)*.65; W = W.copy(); W2 = np.zeros_like(W); W2[:, B.ix["spine05"]] = 1; W = W*(1-lw[:, None])+W2*lw[:, None]
        pm = (up[f].mean(1) < .5); add("suit", v2, f, uv, fuv, W, [tex("parka", img, .72, False, (.62, .66, .60), sheen=.1, spec=.3, bump=.6, hs=(.4, .9), nrm=nrm, deblue=True), tex("trs", img, .85, False, (.17, .16, .17), sheen=.15, spec=.2, hs=(.15, 1.), nrm=nrm)], 1, midx=pm.astype(int))
        if hood: s.hood()
        z = B.fit("clothes/shoes01", "shoes01"); add("shoes", *z[:5], tex("boot", f"{D}/clothes/shoes01/shoes01_diffuse.png", .55, False, (.13, .10, .08)), 1)
    def wear_sweater(s, col=(.30, .27, .22), infl=.012):
        B = s.B; nm = "male_casualsuit02"; v, f, uv, fuv, W, Nn = s._suit(nm, nm, None, 0, None); v2 = v+Nn*infl; leg = W[:, [B.ix[n] for n in B.names if n.startswith(("upperleg", "lowerleg", "foot"))]].sum(1); img = f"{D}/clothes/{nm}/{nm}_diffuse.png"
        hz = B.at("upperleg01.L")[2]; pants = (v[f][:, :, 2].min(1) < hz+.012) & (leg[f].mean(1) > .1); o = s.add("suit", v2, f, uv, fuv, W, [knit("sweater", col), tex("jean", img, .85, False, (.20, .20, .22), bump=.6, hs=(.3, 1.))], 1, midx=pants.astype(int)); z = B.fit("clothes/shoes01", "shoes01"); s.add("shoes", *z[:5], tex("boot", f"{D}/clothes/shoes01/shoes01_diffuse.png", .55, False, (.13, .10, .08)), 1); return o
    def hood(s, col=(.045, .052, .046)):
        """모자를 쓴 모습: 얼굴 앞이 트인 껍질 + 털 테두리"""
        e = (s.B.at("eye.L")+s.B.at("eye.R"))/2; c = e+V(0, .092, .015); n = 72; T = np.linspace(0, 1, 26); u = np.linspace(0, 2*np.pi, n, endpoint=False); Vv = []
        sn = np.sin(u); wt = .5+.5*np.tanh(sn*2.2)
        for t in T:
            y = c[1]-.118+t*.262; rt = 1-.88*max(0, (t-.64)/.36)**2.1; rb = 1-.86*max(0, (t-.42)/.58)**2.4; r = rb*(1-wt)+rt*wt; rx = .118*r+.012*math.sin(t*3); rz = .152*r+.010; dz = -.02*(1-t)+.01*t+.018*wt*max(0, t-.35); low = np.clip(-sn, 0, 1); g = max(0, t-.4); fold = .0035*np.sin(u*5+t*9)+.003*np.sin(u*9-t*14)+(.0075*np.sin(t*34+1.2*np.cos(u*2))+.004*np.sin(t*61+u*3))*low**.7*min(1, g*4)+.0045*np.sin(t*23+u*4)*g; x = np.cos(u)*(rx+fold+.018*low*(1-t)+.030*low*g); z = sn*(rz+fold+.035*low*(1-abs(t-.45))+.022*low*g)+dz; Vv.append(np.stack([x+c[0], np.full(n, y)+.03*sn*(1-t)*-1+.020*low*g, z+c[2]], 1))
        for q in (.5, .02): Vv.append(Vv[-1]*q+Vv[-1].mean(0)*(1-q)+V(0, .004, 0))
        T = np.append(T, [1.02, 1.03]); v = np.concatenate(Vv); i = np.arange(len(T)*n).reshape(-1, n); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); uv = np.stack([np.repeat(T, n)*.3, np.tile(np.linspace(0, .6, n), len(T))], 1)
        def b(nn, p):
            g = nn.noise(300, 4, .65, co=nn.obj()); w = nn.noise(26, 3, .55, .6, co=nn.obj()); xx = nn.math("ABSOLUTE", nn("ShaderNodeSeparateXYZ", {0: nn.obj()}).outputs[0]); sm_ = nn.math("MINIMUM", nn.math("ABSOLUTE", nn.math("SUBTRACT", xx, .052)), 1.); se = nn.math("SUBTRACT", 1., nn.math("DIVIDE", sm_, .0032), clamp=True); st = nn.math("MULTIPLY", nn.math("SUBTRACT", 1., nn.math("DIVIDE", nn.math("ABSOLUTE", nn.math("SUBTRACT", sm_, .0065)), .0011), clamp=True), nn.math("GREATER_THAN", nn("ShaderNodeTexWave", {"Vector": nn.obj(), "Scale": 62.}, bands_direction="Z").outputs[1], .45))
            hh = nn.math("ADD", nn.math("ADD", nn.math("MULTIPLY", w, 3.), nn.math("MULTIPLY", g, .3)), nn.math("ADD", nn.math("MULTIPLY", se, -1.6), nn.math("MULTIPLY", st, -.5))); nn.set(p, "Normal", nn.bump(hh, .55, .012)); wr = nn.ramp(nn.noise(9, 5, .7, co=nn.obj()), [(.42, 0.), (.70, 1.)]); nn.set(p, "Base Color", nn.mix(nn.math("MAXIMUM", se, nn.math("MULTIPLY", st, .8)), nn.mix(nn.math("MULTIPLY", wr, .55), col, tuple(a*1.9 for a in col)), tuple(a*.35 for a in col)))
        o = mesh("hood", v, f, mat("hoodm", col, .75, sheen=.1, spec=.3, build=b), uv=uv, fuv=f, sub=1, parent=s.root); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .012; s.rigid["hood"] = ("head", o)
        rng = np.random.default_rng(3); m = 9000; a = rng.uniform(0, 2*np.pi, m); R = Vv[0]; q = np.stack([np.interp(a, np.append(u, 2*np.pi), np.append(R[:, k], R[0, k])) for k in range(3)], 1); rd = q-c; rd[:, 1] = 0; rd /= np.linalg.norm(rd, axis=1, keepdims=True); K = 7; s_ = np.linspace(0, 1, K); ln = rng.uniform(.018, .042, m); dr = rd*rng.uniform(.35, 1.1, (m, 1))+V(0, -1, 0)*rng.uniform(.2, 1, (m, 1))+rng.normal(0, .28, (m, 3)); P = q[:, None]+rng.normal(0, .005, (m, 1, 3))+dr[:, None]*(ln[:, None]*s_)[..., None]+V(0, 0, -1)*(ln[:, None]*s_**2*.35)[..., None]
        s.rigid["fur"] = ("head", strands("fur", P, .00011*np.linspace(1, .3, K)[None], hair_mat("furm", (.16, .12, .085), .4, .5), s.root))
    def scarf(s, col=(.42, .018, .014), turns=1, r=.036):
        """목에 두른 목도리: 타원 단면 띠가 목을 감고 한쪽 끝이 가슴으로 늘어짐"""
        B = s.B; c = B.at("neck01")*.55+B.at("neck03")*.45; rng = np.random.default_rng(4); T = np.linspace(0, 1, 90); a = T*2*np.pi*2.05-.6; rad = .078+.012*np.sin(a*1.3+1)+.008*np.sin(a*3.1); P = np.stack([c[0]+np.sin(a)*rad*1.06, c[1]+.004-np.cos(a)*rad*1.05-.012, c[2]-.028+.030*T+.012*np.sin(a*.97+.5)-.02*np.cos(a)], 1); E_ = P[-1].copy(); e = np.linspace(0, 1, 15)[1:]; ea = a[-1]+e*1.05; er = rad[-1]*(1-.30*e**.8); P = np.concatenate([P, np.stack([c[0]+np.sin(ea)*er*1.06, c[1]+.004-np.cos(ea)*er*1.05-.012*(1-e*.6), E_[2]-.052*e**1.25], 1)]); th = np.r_[np.ones(len(T)), 1-.45*np.minimum(1, e*1.6)]       # 끝자락은 앞쪽 띠 안으로 말아 넣음 (잘린 단면이 턱 밑에 보이지 않게)
        n = 28; u = np.linspace(0, 2*np.pi, n, endpoint=False); Vv = []
        for i, p in enumerate(P):
            out = p-c; out[2] = 0; out /= np.linalg.norm(out); w = r*(1+.12*np.sin(i*.35))*(.55+.45*th[i]); t = .017*(1+.1*np.sin(i*.5+1))*th[i]; fold = .0045*np.sin(u*3+i*.11)+.003*np.sin(u*5-i*.17); Vv.append(p+out[None]*((t+fold)*np.cos(u))[:, None]+np.array([0, 0, 1.])[None]*((w+fold)*np.sin(u))[:, None])
        v = np.concatenate(Vv); i = np.arange(len(P)*n).reshape(-1, n); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); uv = np.stack([np.repeat(np.arange(len(P))/(len(T)-1), n)*.35, np.tile(np.linspace(0, .1, n), len(P))], 1)
        W = np.zeros((len(v), len(B.names)), np.float32); W[:, B.ix["neck01"]] = .5; W[:, B.ix["spine01"]] = .5; m = knit("scarf"+str(col[0]), col, 420); s.add("scarf", v, f, uv, f, W, m, 1)
        # 늘어진 끝
        k = 40; q = np.linspace(0, 1, k); m2 = 15; x = np.linspace(-1, 1, m2); st = E_; ex = np.array([.055, -.03, -.02]); Vv = []
        ch = B.at("spine01"); fr = ch[1]-.135
        for i, a_ in enumerate(q): cc = np.array([.052+.012*np.sin(a_*4), lerp(E_[1]-.03, fr-.012-.02*np.sin(a_*3), min(1, a_*4)), c[2]-.03-a_*.36]); wd = .046+.006*np.sin(a_*7); Vv.append(np.stack([cc[0]+x*wd, cc[1]-.007*np.cos(x*6+a_*5)-.006*np.sin(x*2.5+a_*9), np.full(m2, cc[2])+.004*np.sin(x*3)], 1))
        v = np.concatenate(Vv); i = np.arange(k*m2).reshape(k, m2); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack([np.repeat(q, m2)*.2, np.tile(np.linspace(0, .12, m2), k)], 1); W = np.zeros((len(v), len(B.names)), np.float32); W[:, B.ix["spine01"]] = 1; o = s.add("scarfend", v, f, uv, f, W, knit("scarfE"+str(col[0]), col, 420, bands=[(q_*.2, (q_+.062)*.2) for q_ in (.74, .87)]), 1); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .009
    def backtail(s, col=(.42, .018, .014), L=.46):
        """목도리 한쪽 끝을 왼 어깨 너머 등 뒤로 넘김 (외투 표면을 따라감)"""
        B = s.B; v, W, o = s.parts["suit"]; f = [list(q.vertices) for q in o.data.polygons]; bvh = BVHTree.FromPolygons(v.tolist(), f); nk = B.at("neck01"); sp = B.at("spine01"); k, w = 64, 17; q = np.linspace(0, 1, k); x = np.linspace(-1, 1, w); a = np.array([[.052, -.150, nk[2]-.030], [.105, -.085, nk[2]+.055], [.115, .02, nk[2]+.075], [.100, .12, nk[2]+.02], [.085, .22, nk[2]-.10], [.080, .24, nk[2]-.10-L*.5], [.092, .24, nk[2]-.10-L]]); t = np.linspace(0, 1, len(a)); P = np.stack([np.interp(q, t, a[:, i]) for i in range(3)], 1)
        from scipy.ndimage import gaussian_filter1d; P = gaussian_filter1d(P, 3, axis=0, mode="nearest"); ax = np.array([0, sp[1]]); X = np.zeros((k, w, 3))
        dv = np.array([[0, -1, 0], [.15, -.7, .7], [.2, .1, 1], [.1, .7, .7], [0, 1, .15], [0, 1, 0], [0, 1, 0]], float); DV = np.stack([np.interp(q, t, dv[:, i]) for i in range(3)], 1); DV /= np.linalg.norm(DV, axis=1, keepdims=True)
        for i in range(k):
            wd = .050+.005*math.sin(i*.2); lat = np.cross(np.gradient(P, axis=0)[i], DV[i]); lat /= np.linalg.norm(lat); lat *= np.sign(lat[0]+1e-9)
            for j in range(w): r = P[i]+lat*x[j]*wd; h = bvh.ray_cast((r+DV[i]*.22).tolist(), (-DV[i]).tolist())[0]; X[i, j] = np.array(h)+DV[i]*.013 if h is not None and np.linalg.norm(np.array(h)-r) < .2 else r
        X = gaussian_filter1d(gaussian_filter1d(X, 2.2, axis=0, mode="nearest"), 1.2, axis=1, mode="nearest"); n_ = np.cross(np.gradient(X, axis=0), np.gradient(X, axis=1)); n_ /= np.linalg.norm(n_, axis=2, keepdims=True)+1e-9; n_ *= np.sign((n_*(X-np.array([0, ax[1], sp[2]-.1]))).sum(2, keepdims=True)); X = X+n_*(.006+.004*np.sin(x[None]*4+q[:, None]*9)+.003*np.sin(q[:, None]*31))[..., None]; i = np.arange(k*w).reshape(k, w); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); uv = np.stack([np.repeat(q, w)*.3, np.tile(np.linspace(0, .12, w), k)], 1); W2 = np.zeros((k*w, len(B.names)), np.float32); W2[:, B.ix["spine01"]] = 1; o = s.add("scarfback", X.reshape(-1, 3), f, uv, f, W2, knit("scarfB"+str(col[0]), col, 420, bands=[(q_*.3, (q_+.026)*.3) for q_ in (.885, .94)]), 1); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .010; so.offset = 0
        rng = np.random.default_rng(5); m = 46; fx = np.linspace(0, w-1, m); e0 = np.stack([np.interp(fx, np.arange(w), X[-1, :, c_]) for c_ in range(3)], 1); K = 6; s_ = np.linspace(0, 1, K); FP = e0[:, None]+np.stack([rng.normal(0, .004, (m, 1))*s_[None], np.zeros((m, K))+.004*s_[None], -(.045+rng.normal(0, .006, (m, 1)))*s_[None]], -1); s.rigid["fringe"] = ("spine01", strands("fringe", FP, .0013*np.ones(K)[None], knit("fr"+str(col[0]), col, 420), s.root))
    def drape(s, part="suit", mats=(0,), frames=24, shrink=-.07, mass=.35, tens=14, bend=2.5, pin=None, gravity=1., keep=0):
        """현재 포즈에서 천 시뮬레이션으로 주름을 만들고, 결과를 정지 자세로 되돌려 저장(이후 포즈에도 주름이 따라감)"""
        S = scene(); v, W, o = s.parts[part]; me = o.data; mi = np.zeros(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); P = s.B.skin(v, W); F = [list(p.vertices) for p, m in zip(me.polygons, mi) if m in mats]; u = np.unique(np.concatenate(F)); ix = -np.ones(len(v), int); ix[u] = np.arange(len(u)); F = [[int(ix[a]) for a in q] for q in F]
        t = mesh("tmpcloth", P[u], F, None); bv, bf, *_, bW, _ = s.B.part(); b = mesh("tmpbody", s.B.skin(bv, bW), bf, None); cm = b.modifiers.new("c", "COLLISION"); b.collision.thickness_outer = .006; b.collision.cloth_friction = 12
        g = np.zeros(len(u)); ed = np.zeros(len(u), int); from collections import Counter; c = Counter()
        for q in F:
            for i in range(len(q)): a_, b_ = q[i], q[(i+1) % len(q)]; c[(min(a_, b_), max(a_, b_))] += 1
        bd = np.array([k for k, n in c.items() if n == 1]).ravel(); zt = v[u][:, 2]; top = zt[bd] > s.B.at("spine01")[2]-.03; g[bd[top]] = 1; hands = np.abs(v[u][bd, 0]) > .30; g[bd[hands]] = 1
        if pin is not None: g = np.maximum(g, pin(v[u]))
        vg = t.vertex_groups.new(name="pin"); [vg.add([int(i)], float(g[i]), "REPLACE") for i in np.nonzero(g)[0]]
        m = t.modifiers.new("cloth", "CLOTH"); q = m.settings; q.quality = 5; q.mass = mass; q.tension_stiffness = q.compression_stiffness = tens; q.shear_stiffness = tens*.4; q.bending_stiffness = bend; q.shrink_min = shrink; q.vertex_group_mass = "pin"; q.effector_weights.gravity = gravity; m.collision_settings.distance_min = .004; m.collision_settings.collision_quality = 2; m.point_cache.frame_end = frames+2
        f0 = S.frame_current
        for i in range(1, frames+1): S.frame_set(i)
        dg = bpy.context.evaluated_depsgraph_get(); e = t.evaluated_get(dg).to_mesh(); R = np.zeros(len(u)*3, np.float32); e.vertices.foreach_get("co", R); R = R.reshape(-1, 3).astype(float); S.frame_set(f0); bpy.data.objects.remove(t); bpy.data.objects.remove(b)
        A = np.einsum("vb,bij->vij", W[u], s.B.M); T = W[u]@s.B.t; v[u] = np.linalg.solve(A, (R-T)[..., None])[..., 0]; s.parts[part][0] = v; s.update(); return s
    def look(s, L, R=None):
        """시선: 눈알을 돌림 (yaw, pitch)"""
        for b, a in (("eye.L", L), ("eye.R", R or L)): s.B.R0[b] = rot3(a[0], a[1])
        s.B.solve(); return s
def rot3(yaw, pitch=0, roll=0): return mh.rot((0, 0, 1), yaw)@mh.rot((1, 0, 0), pitch)@mh.rot((0, 1, 0), roll)
