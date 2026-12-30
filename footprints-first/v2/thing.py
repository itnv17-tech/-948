"""그것. 키 3.1m. 문이 열릴 때까지 전신을 보여주지 않는다.
어둠 속에서는 마른 사람의 살과 뼈처럼 보이고, 밝은 곳에서 보면 누군가 손으로 깎고 꿰맨 물건이다."""
from kit import *
FOOT = .54; STRIDE = 1.70
def blob_mesh(fn, lo, hi, res, mat_, name, iso=0., smooth=True):
    """음함수 -> 메시 (마칭 큐브 대용: Blender 볼륨 없이 스킴이미지로)"""
    from skimage.measure import marching_cubes
    ax = [np.arange(l, h, res) for l, h in zip(lo, hi)]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1); F_ = fn(X); v, f, _, _ = marching_cubes(F_, iso, spacing=(res,)*3); v += np.array([a[0] for a in ax]); vol = np.einsum('ij,ij->i', v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])).sum(); f = f if vol > 0 else f[:, ::-1]; return mesh(name, v, f, mat_, smooth=smooth) if name else (v, f)
def cap(p, a, b, ra, rb):
    a = np.asarray(a, float); b = np.asarray(b, float); ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab), 0, 1); return np.linalg.norm(p-a-t[..., None]*ab, axis=-1)-(ra+(rb-ra)*t)
def smin(a, b, k): h = np.clip(.5+.5*(b-a)/k, 0, 1); return b+(a-b)*h-k*h*(1-h)
TOES = [(-.052, .200, .0175, .0155), (-.024, .245, .0125, .0120), (.002, .240, .0115, .0112), (.027, .212, .0105, .0102), (.050, .172, .010, .0095)]   # x, 길이, 뿌리, 끝 (오른발 기준, 안쪽이 -x)
def foot_sdf(p, side=1, curl=0.):
    """발 원점 = 발바닥 중앙, +Y = 발끝. 뒤꿈치 y=-.27, 가운뎃발가락 끝 y=+.27"""
    p = p.copy(); p[..., 0] *= side; d = cap(p, (.004, -.232, .036), (.0, -.10, .044), .034, .030); d = smin(d, cap(p, (0, -.10, .046), (-.012, .015, .030), .030, .027), .03); d = smin(d, cap(p, (.006, -.12, .030), (.026, .01, .020), .020, .018), .03)
    d = smin(d, cap(p, (0, -.205, .06), (0, -.200, .20), .030, .024), .035); d = smin(d, cap(p, (0, -.245, .05), (0, -.235, .20), .010, .008), .02)
    for x, L, r0, r1 in TOES:
        a = np.array([x*.62, -.005-abs(x)*.25, .024]); tip = np.array([x*1.95+.004, .275-(TOES[1][1]-L)*1.0, r1*.95]); m1 = a+(tip-a)*.40+V(0, 0, .030); m2 = a+(tip-a)*.74+V(0, 0, .013); t = cap(p, a, m1, r0*1.0, r0*.92)
        t = np.minimum(t, np.linalg.norm(p-m1, axis=-1)-r0*1.13); t = smin(t, cap(p, m1, m2, r0*.86, r1*.92), .006); t = np.minimum(t, np.linalg.norm(p-m2, axis=-1)-r1*1.10); t = smin(t, cap(p, m2, tip, r1*.88, r1*.8), .005); d = smin(d, t, .010)
        d = smin(d, cap(p, (x*.35, -.12, .062), m1*[1, .3, 1]+V(0, 0, .002), .006, .007), .010)      # 힘줄
    return np.maximum(d, -p[..., 2]+.0005)
def foot_print(xs, ys, side=1):
    """발자국 깊이맵: 발바닥이 눈에 남기는 눌림(0~1)"""
    Z = np.linspace(.001, .05, 12); X, Y = np.meshgrid(xs, ys); o = np.zeros(X.shape)
    for z in Z: o = np.maximum(o, np.where(foot_sdf(np.stack([X, Y, np.full(X.shape, z)], -1), side) < .0025, 1-z/.09, 0))
    return o
def thing_mats(frost=.55):
    def b(n, p):
        co = n.obj(); st = n.noise(34, 5, .6, .4, co=n.map(co, (1, 1, .22))); cr = n("ShaderNodeTexVoronoi", {"Vector": n.map(co, (1, 1, .35)), "Scale": 42.}, feature="DISTANCE_TO_EDGE").outputs[0]; fine = n.noise(300, 4, .7, co=co)
        up = n("ShaderNodeSeparateXYZ", {"Vector": n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; fr = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", up, .22), n.math("ADD", n.math("MULTIPLY", n.noise(9, 4, .65, co=co), .55), n.math("MULTIPLY", n.noise(120, 3, .7, co=co), .38))), [(.50, 0.), (.66, 1.)]), frost)
        n.set(p, "Base Color", n.mix(fr, n.mix(st, (.010, .009, .010), (.030, .026, .025)), (.62, .68, .75))); n.set(p, "Roughness", n.math("ADD", n.math("MULTIPLY", fr, .35), n.math("ADD", .34, n.math("MULTIPLY", fine, .2))))
        n.set(p, "Normal", n.bump(n.math("ADD", n.math("ADD", n.math("MULTIPLY", st, 1.), n.math("MULTIPLY", n.math("MINIMUM", cr, .12), 4.)), n.math("ADD", n.math("MULTIPLY", fine, .25), n.math("MULTIPLY", fr, .6))), .75, .0045))
    return mat("thingskin", (.02, .018, .018), .4, spec=.5, build=b)
def cloth_mat(frost=.5):
    def b(n, p):
        co = n.obj(); wv = n("ShaderNodeTexWave", {"Vector": co, "Scale": 260., "Distortion": 1.}, bands_direction="Z").outputs[1]; w2 = n("ShaderNodeTexWave", {"Vector": co, "Scale": 260., "Distortion": 1.}, bands_direction="X").outputs[1]; g = n.noise(14, 5, .65, co=co); f = n.noise(160, 4, .7, co=co)
        up = n("ShaderNodeSeparateXYZ", {"Vector": n("ShaderNodeNewGeometry").outputs["Normal"]}).outputs[2]; fr = n.math("MULTIPLY", n.ramp(n.math("ADD", n.math("MULTIPLY", up, .16), n.math("ADD", n.math("MULTIPLY", n.noise(4, 5, .7, co=n.map(co, (1, 1, .35))), .45), n.math("MULTIPLY", n.noise(95, 5, .8, co=co), .52))), [(.52, 0.), (.66, .8)]), frost); n.set(p, "Base Color", n.mix(fr, n.mix(g, (.008, .008, .009), (.032, .028, .025)), (.55, .60, .68))); n.set(p, "Normal", n.bump(n.math("ADD", n.math("MULTIPLY", n.math("ADD", wv, w2), .18), n.math("ADD", n.math("MULTIPLY", g, 1.2), n.math("MULTIPLY", f, .5))), .6, .006))
    return mat("canvas", (.02, .018, .017), .92, spec=.15, build=b)
_foot = {}
def foot(side=1, name="foot", mats=None, res=.0032):
    k = (side, res)
    if k not in _foot: _foot[k] = blob_mesh(lambda p: foot_sdf(p, side), (-.10, -.29, -.004), (.10, .30, .235), res, None, None)
    v, f = _foot[k]; return mesh(name, v, f, mats)
def leg(side=1, m=None, cm=None, knee=1.05, bend=.10, name="leg", foot_=True, top=1.62):
    """발 + 정강이 + 무릎 + 허벅지. 원점은 발바닥, +Y가 앞(발끝)"""
    r = obj(name, None); k = V(0, -.17+bend, knee); an = V(0, -.205, .17); hp = V(-side*.05, -.12, top)
    def sdf(p): d = cap(p, an, an+(k-an)*.30+V(0, -.012, 0), .025, .037); d = smin(d, cap(p, an+(k-an)*.30+V(0, -.012, 0), k, .037, .030), .04); d = smin(d, cap(p, an+V(0, .012, 0), k+V(0, .022, -.03), .012, .016), .012); d = smin(d, np.linalg.norm((p-k-V(0, .012, 0))/[1, .95, 1.25], axis=-1)-.046, .03); d = smin(d, cap(p, k, hp, .034, .062), .05); return d
    lo = np.minimum(np.minimum(an, k), hp)-.09; hi = np.maximum(np.maximum(an, k), hp)+.09; o = blob_mesh(sdf, lo, hi, .0085, m, name+"shin"); o.parent = r
    if foot_: f = foot(side, name+"foot", m); f.parent = r
    rng = np.random.default_rng(11+side); Vv, Ff, off = [], [], 0      # 정강이에 감긴 해진 천
    for i in range(5):
        t0 = rng.uniform(.10, .75); P = []; c0 = an+(k-an)*t0
        for q in np.linspace(0, 1, 34): a = q*2*np.pi*1.6+i; z = t0+q*.13; c = an+(k-an)*z; rr = .044+.006*np.sin(q*11+i); P.append(c+V(np.cos(a)*rr, np.sin(a)*rr, 0))
        P = np.array(P); wd = rng.uniform(.018, .034); a = P+V(0, 0, wd); v = np.stack([P, a], 1).reshape(-1, 3)+rng.normal(0, .0016, (68, 3)); j = np.arange(33)*2; Vv.append(v); Ff.append(np.stack([j, j+2, j+3, j+1], -1)+off); off += len(v)
    w = mesh(name+"wrap", np.concatenate(Vv), np.concatenate(Ff), cm or m); so = w.modifiers.new("t", "SOLIDIFY"); so.thickness = .004; ss = w.modifiers.new("s", "SUBSURF"); ss.levels = ss.render_levels = 1; w.parent = r; return r
def hand(side=1, m=None, name="hand", curl=(10, 16, 14), spread=1., res=.0032, forearm=.55, thumb=25, curls=None):
    """손목이 원점, 손가락은 -Z로 늘어짐. 손가락 길이 30cm. 손바닥은 -X*side 쪽"""
    segs = []; L = [(-.030, .098, .072, .052), (-.010, .110, .082, .058), (.011, .104, .077, .054), (.031, .084, .060, .046)]
    for i, (x, a, b_, c) in enumerate(L):
        p = V(x*1.0, 0, -.115-.006*(1.5-abs(i-1.5))); ang = 0; fan = math.radians((i-1.5)*3.2*spread); pts = [p]
        for ln, cu in zip((a, b_, c), curls[i] if curls else curl): ang += math.radians(cu+(i*2.2-3)); d = V(math.sin(fan), -math.sin(ang), -math.cos(ang)*math.cos(fan)); pts.append(pts[-1]+d*ln)
        segs.append((V(x*.45, 0, -.012), pts, .0098-.0006*abs(i-1)))
    th = math.radians(thumb); p0 = V(-.030, -.004, -.045); p1 = p0+V(-.045, -.012, -.055); p2 = p1+V(-.020, -.022, -.070); p3 = p2+V(-.002, -.020, -.052); allp = np.concatenate([np.array(s[1]) for s in segs]+[np.array([p0, p1, p2, p3, V(0, 0, forearm*.0+.06)])])
    hand.pts = [np.array(s_[1])*[side, 1, 1] for s_ in segs]
    def sdf(p):
        d = cap(p, (0, 0, .05), (0, 0, -.01), .021, .022)
        for x, a, *_ in L: d = smin(d, cap(p, (x*.45, 0, -.012), (x, 0, -.115), .0105, .0112), .012)
        for w, pts, r in segs:
            for j in range(3): d = smin(d, cap(p, pts[j], pts[j+1], r*(1-.10*j), r*(.86-.10*j)), .004); d = smin(d, np.linalg.norm(p-pts[j], axis=-1)-r*(1.22-.10*j), .004)
            d = smin(d, cap(p, pts[3], pts[3]+(pts[3]-pts[2])*.42, r*.62, r*.16), .004)      # 뾰족한 끝
        for a, b_, r, q in ((p0, p1, .0125, .011), (p1, p2, .0108, .0092), (p2, p3, .0092, .0062)): d = smin(d, cap(p, a, b_, r, q), .006)
        d = smin(d, np.linalg.norm(p-p1, axis=-1)-.0128, .004); return smin(d, np.linalg.norm(p-p2, axis=-1)-.0112, .004)
    v, f = blob_mesh(sdf, allp.min(0)-.03-V(0, 0, .03), allp.max(0)+.03, res, None, None); v = v*[side, 1, 1]; f = f if side > 0 else f[:, ::-1]; return mesh(name, v, f, m)

# ------------------------------------------------------------ 전신
SH, TH_ = .86, .80; ANK = V(0, -.205, .17); UA, FA = .62, .66
_seg = {}
def _segm(k, sdf, lo, hi, res=.008):
    if k not in _seg: _seg[k] = blob_mesh(sdf, lo, hi, res, None, None)
    return _seg[k]
def shin_mesh():
    f = lambda p: smin(smin(smin(cap(p, (0, 0, 0), (0, -.012, -.26), .036, .034), cap(p, (0, -.012, -.26), (0, 0, -SH), .034, .024), .04), cap(p, (0, .022, -.03), (0, .012, -SH), .015, .012), .012), np.linalg.norm((p-V(0, .012, 0))/[1, .95, 1.25], axis=-1)-.045, .03); return _segm("shin", f, V(-.08, -.09, -SH-.05), V(.08, .09, .08), .007)
def bone(k, L, r0, r1, knob): f = lambda p: smin(cap(p, (0, 0, 0), (0, 0, -L), r0, r1), np.linalg.norm(p, axis=-1)-knob, .03); m = max(r0, r1, knob)+.02; return _segm(k, f, V(-m, -m, -L-m), V(m, m, m), .008)
def aim(a, b, fwd=(0, 1, 0)):
    """-Z가 a->b, +Y가 fwd에 가까운 회전"""
    z = np.asarray(a, float)-np.asarray(b, float); z /= np.linalg.norm(z); y = np.asarray(fwd, float); y = y-z*(y@z); y /= np.linalg.norm(y)+1e-9; x = np.cross(y, z); return np.stack([x, y, z], 1)
def rz(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])
def rx(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): a = math.radians(a); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def ik(a, c, l1, l2, pole):
    a = np.asarray(a, float); c = np.asarray(c, float); d = c-a; L = np.linalg.norm(d); d /= L; L = min(L, (l1+l2)*.9995); x = (l1*l1-l2*l2+L*L)/(2*L); h = math.sqrt(max(0, l1*l1-x*x)); p = np.asarray(pole, float); p = p-d*(p@d); p /= np.linalg.norm(p)+1e-9; return a+d*x+p*h, a+d*L
def robe(seed=2, na=260, nt=150):
    """어깨에서 허벅지까지 늘어진 좁고 긴 넝마. 골반 기준 좌표(어깨 z=.80, 밑단 z=-.62)"""
    rng = np.random.default_rng(seed); th = np.linspace(0, 2*np.pi, na, endpoint=False); t = np.linspace(0, 1, nt); Tm, A = np.meshgrid(t, th, indexing="ij"); z = np.interp(t, [0, .05, .10, .16, 1], [.985, .90, .845, .78, -.66]); wx = np.interp(t, [0, .05, .10, .16, .30, .55, 1], [.048, .085, .20, .245, .215, .185, .225]); wy = np.interp(t, [0, .05, .10, .16, .30, .55, 1], [.048, .070, .085, .110, .125, .120, .165])
    amp = np.interp(t, [0, .12, .3, 1], [.0, .02, .07, .17])[:, None]; w = A+.35*np.sin(2*A+1)+.10*np.sin(3*A-2)+.25*np.sin(Tm*2.2+A); f = np.sin(11*w)+.55*np.sin(17*w+1.7+1.3*Tm)+.35*np.sin(29*w+4-2*Tm); f = np.sign(f)*np.abs(f)**.85*.62; k = 1+amp*f; sag = .018*np.sin(3*A+Tm*13)*np.clip(1-abs(Tm-.35)/.25, 0, 1); x = wx[:, None]*np.sign(np.cos(A))*np.abs(np.cos(A))**.86*k; y = wy[:, None]*np.sin(A)*k-.012-.03*np.clip((t-.2), 0, 1)[:, None]*0+sag*.6; Z = z[:, None]+.010*np.sin(5*A+1)*Tm
    x += .010*rng.normal(0, 1, (nt, 1)).cumsum(0)/6*Tm; i = np.arange(na*nt).reshape(nt, na); j = np.roll(i, -1, 1); F_ = np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1)
    n1 = np.interp(np.arange(na), np.arange(0, na+1, 10), np.append(q := rng.uniform(0, 1, 26), q[0])); n2 = np.interp(np.arange(na), np.arange(0, na+1, 4), np.append(q := rng.uniform(0, 1, 65), q[0])); lim = 1-.30*n1**1.5-.16*n2**2; keep = t[1:, None] < np.minimum(lim, np.roll(lim, -1))[None]; hole = np.zeros((nt-1, na), bool)
    for _ in range(13): a0, t0, da, dt = rng.uniform(0, 6.28), rng.uniform(.38, .9), rng.uniform(.012, .04), rng.uniform(.02, .07); hole |= (((A[1:]-a0+np.pi) % (2*np.pi)-np.pi)/da)**2+((Tm[1:]-t0)/dt)**2 < 1+.5*rng.normal(0, .4, (nt-1, na))
    return np.stack([x, y, Z], -1).reshape(-1, 3), F_[keep & ~hole].reshape(-1, 4)
def torso_sdf(p, strut=True):
    d = cap(p, (0, 0, -.02), (0, -.01, .30), .115, .095); d = smin(d, cap(p, (0, -.01, .30), (0, -.03, .74), .10, .15), .08); d = smin(d, cap(p, (-.21, -.03, .80), (.21, -.03, .80), .062, .062), .07); d = smin(d, cap(p, (0, -.03, .78), (0, .02, 1.02), .05, .036), .04); d = smin(d, cap(p, (-.10, 0, -.03), (.10, 0, -.03), .10, .10), .06)
    for s in (-1, 1) if strut else (): d = smin(d, cap(p, (s*.23, -.03, .79), (s*.275, -.01, .20), .040, .034), .03)
    return d
class Thing:
    """좌표: 앞이 +Y. 골반 기준 뼈대. lamp: 얼굴 등의 밝기"""
    def __init__(s, frost=.55, lamp=0., scarf=True, cloth=True, lampcol=(1, .60, .26), seed=0, strut=True):
        s.root = obj("thing", None); s.m = thing_mats(frost); s.c = cloth_mat(frost*.9); s.o = {}; m = s.m
        def put(k, vf, mm=m, sub=0): o = mesh("t"+k, vf[0], vf[1], mm, parent=s.root, sub=sub); o.rotation_mode = "QUATERNION"; s.o[k] = o; return o
        for sd, k in ((1, "R"), (-1, "L")): o = foot(sd, "tfoot"+k, m); o.parent = s.root; o.rotation_mode = "QUATERNION"; s.o["foot"+k] = o; put("shin"+k, shin_mesh()); put("thigh"+k, bone("thigh", TH_, .060, .036, .062)); put("ua"+k, bone("ua", UA, .036, .026, .044)); put("fa"+k, bone("fa", FA, .029, .019, .033)); h = hand(sd, m, "thand"+k, res=.0032); h.parent = s.root; h.rotation_mode = "QUATERNION"; s.o["hand"+k] = h; s.fp = {**getattr(s, "fp", {}), k: hand.pts}
        tv, tf = _segm("torso" if strut else "torso0", lambda p: torso_sdf(p, strut), V(-.42, -.24, -.20), V(.42, .24, 1.06), .012)
        if cloth: tv = tv.copy(); q = np.clip((.62-tv[:, 2])/.22, 0, 1); q = q*q*(3-2*q); tv[:, :2] *= np.where(np.abs(tv[:, :1]) < .19, 1-.30*q[:, None], 1)      # 외투에 덮인 배는 가늘게: 천이 흔들려도 몸통이 뚫고 나오지 않음
        put("torso", (tv, tf))
        if cloth: v, f = robe(); o = put("cloth", (v, f), s.c, 1); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .007; s.cv = v
        hd = s.hd = obj("head", None, parent=s.root); hd.rotation_mode = "QUATERNION"; bk = mat("hb", (.012, .012, .013), .55, .5, build=lambda n, p: (n.set(p, "Normal", n.bump(n.noise(60, 5, .7, co=n.obj()), .4, .004)), n.set(p, "Base Color", n.mix(n.math("MULTIPLY", n.ramp(n.noise(46, 6, .8, co=n.obj()), [(.52, 0.), (.70, .7)]), frost), (.013, .012, .013), (.5, .56, .64))))); R = .215   # 원반 축 = +Y(앞)
        q = (math.radians(-90), 0, 0); lathe("disc", [(.0001, -.075), (R*.45, -.072), (R*.80, -.050), (R*.98, -.012), (R, .010), (R*1.0, .030), (R*.94, .034), (R*.90, .026)], bk, (0, 0, .0), rot=q, n=80, parent=hd); lathe("bolt", [(.0001, -.09), (.03, -.088), (.034, -.07)], bk, (0, 0, 0), rot=q, n=20, parent=hd)
        s.lm = m2 = bpy.data.materials.new("lens"); m2.use_nodes = True; n = N(m2); b = n.n.get("Principled BSDF"); co = n.obj(); rr = n("ShaderNodeVectorMath", {0: n.map(co, (1, 1, 0))}, operation="LENGTH").outputs[1]; rg = n("ShaderNodeTexWave", {"Vector": co, "Scale": 26.}, wave_type="RINGS", rings_direction="Z").outputs[1]; n.set(b, "Base Color", (.9, .85, .75)); n.set(b, "Roughness", .12); n.set(b, "Normal", n.bump(rg, .8, .01)); fall = n.ramp(rr, [(0., 1.), (.06, .85), (.14, .42), (.20, .22)]); n.set(b, "Emission Color", lampcol); e = n.math("MULTIPLY", fall, n.math("ADD", .72, n.math("MULTIPLY", rg, .5))); s.ln = n.math("MULTIPLY", e, 1.); n.set(b, "Emission Strength", s.ln); s.nn = n; lathe("lens", [(.0001, .050), (R*.3, .048), (R*.6, .041), (R*.90, .027)], m2, rot=q, n=72, parent=hd); s.lcol = lampcol
        s.sp = light("SPOT", (0, .17, 0), 1, lampcol, .09, spot_size=math.radians(120), spot_blend=.8); s.sp.parent = hd; s.sp.rotation_euler = (math.radians(90), 0, 0); s.gl = light("POINT", (0, .16, 0), 1, lampcol, .08); s.gl.parent = hd
        if scarf: s._scarf()
        s.lamp(lamp); s.pose()
    def sethand(s, k, **kw):
        """손을 다른 손가락 모양으로 바꿈"""
        o = s.o["hand"+k]; bpy.data.objects.remove(o, do_unlink=True); h = hand(1 if k == "R" else -1, s.m, "thand"+k, **kw); h.parent = s.root; h.rotation_mode = "QUATERNION"; s.o["hand"+k] = h; s.fp[k] = hand.pts; return s
    def finger(s, k, i):
        """손가락 i(0=검지)의 마디 위치 네 개 (세계 좌표)"""
        o = s.o["hand"+k]; Q = np.array(o.rotation_quaternion.to_matrix()); R = rz(math.degrees(s.root.rotation_euler[2])); return np.array([R@(np.array(o.location)+Q@p)+np.array(s.root.location) for p in s.fp[k][i]])
    def lamp(s, k, spot=26.): s.ln.node.inputs[1].default_value = 7.*k+.0001; s.sp.data.energy = spot*k; s.gl.data.energy = 2.2*k; s.sp.hide_render = s.gl.hide_render = bool(k <= 0)
    def _scarf(s):
        import people; n = 24; T = np.linspace(0, 1, 70); a = T*2*np.pi*1.55-.4; P = np.stack([np.sin(a)*(.092+.01*np.sin(a*2)), .0+np.cos(a)*(.092+.008*np.sin(a*3)), .905+.05*T+.014*np.sin(a+.6)], 1); u = np.linspace(0, 2*np.pi, n, endpoint=False); Vv = [p+(d := p*[1, 1, 0]/np.linalg.norm(p[:2]))[None]*((.013+.004*np.sin(u*3+i*.2))*np.cos(u))[:, None]+V(0, 0, 1)[None]*((.034+.004*np.sin(u*5-i*.13))*np.sin(u))[:, None] for i, p in enumerate(P)]; v = np.concatenate(Vv); i = np.arange(70*n).reshape(-1, n); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); m = people.knit("oldscarf", (.17, .030, .024), 420, 1.); uv = np.stack([np.repeat(T, n)*.35, np.tile(np.linspace(0, .1, n), 70)], 1); s.o["scarf"] = mesh("sc", v, f, m, uv=uv, fuv=f, sub=1, parent=s.root)
        me = people.knit("oldscarfE", (.17, .030, .024), 420, 1., bands=[(q_*.25, (q_+.040)*.25) for q_ in (.56, .64)], bcol=(.30, .26, .20))
        for back in (0, 1): s._end(me, back)
    def _end(s, m, back):
        k, w = 60, 21; q = np.linspace(0, 1, k); x = np.linspace(-1, 1, w); X = .07+.045*x[None]*(1-.15*q[:, None])+.012*np.sin(q*5)[:, None]; Y = .135+.055*np.minimum(1, q*3)[:, None]+.010*np.cos(x*5+q[:, None]*6)+.02*np.sin(q*4)[:, None]; Z = .915-q[:, None]*(.62+.36*back)+.0*x; X, Y = (X, Y) if not back else (-X*.8, -Y*.93); i = np.arange(k*w).reshape(k, w); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); rng = np.random.default_rng(4+back); e = 1-.22*rng.random(w-1)**.7; hol = rng.random((k-1, w-1)) < .012; keep = (q[1:, None] < e[None]) & ~hol; o = mesh("sce", np.stack([X+rng.normal(0, .0009, X.shape), Y, Z], -1).reshape(-1, 3), f[keep], m, uv=np.stack([np.repeat(q, w)*.25, np.tile(np.linspace(0, .12, w), k)], 1), fuv=f[keep], sub=1, parent=s.root); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .008; s.o["scarfe%d" % back] = o; me = o.data; vv = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get("co", vv); vv = vv.reshape(-1, 3).astype(float); s.ends = getattr(s, "ends", {}); s.ends["scarfe%d" % back] = (vv, np.clip((vv[:, 2].max()-vv[:, 2])/np.ptp(vv[:, 2]), 0, 1))
    def pose(s, pos=(0, 0, 0), yaw=0., feet=None, hip=1.60, lean=0., side=0., arms=((4, 3, 6), (4, 3, 6)), head=(0, 0, 0), sway=0., hands=(0, 0), tyaw=0., handpos=None, handrot=None, wind=None):
        """feet: ((x, y, 들림, 발끝각), (…)) 오른발/왼발, 몸 좌표. arms: (벌림, 앞으로, 팔꿈치). 모두 도"""
        from mathutils import Quaternion
        def st(k, M, t): o = s.o[k]; o.location = t; o.rotation_quaternion = Matrix(np.asarray(M).tolist()).to_quaternion()
        s.root.location = pos; s.root.rotation_euler = (0, 0, math.radians(yaw)); feet = feet or ((.15, 0, 0, 0), (-.15, 0, 0, 0)); H = V(0, 0, hip); T = rz(tyaw)@rx(-lean)@ry(side); st("torso", T, H)
        if "cloth" in s.o: st("cloth", T, H)
        s._wind(wind, T)
        for k in ("scarf", "scarfe0", "scarfe1"):
            if k in s.o: s.o[k].rotation_mode = "QUATERNION"; st(k, T, H)
        for (x, y, lf, a), sd, k in zip(feet, (1, -1), "RL"): F = rz(a)@rx(lf[1] if not np.isscalar(lf) else 0); z = lf[0] if not np.isscalar(lf) else lf; p = V(x, y, z); st("foot"+k, F, p); an = p+F@ANK; hp = H+T@V(sd*.10, 0, -.03); kn, an2 = ik(hp, an, TH_, SH, F@V(0, 1, .15)); st("thigh"+k, aim(hp, kn, F@V(0, 1, 0)), hp); st("shin"+k, aim(kn, an, F@V(0, 1, 0)), kn); legs = (*legs, (T.T@(hp-H), T.T@(kn-H))) if sd < 0 else ((T.T@(hp-H), T.T@(kn-H)),)
        if "cloth" in s.o: s._drape(legs, wind, T)
        s.wr = {}
        for i, (sd, k) in enumerate(((1, "R"), (-1, "L"))):
            ab, fw, el = arms[i]; sh = H+T@V(sd*.23, -.03, .79); A = T@ry(-sd*ab)@rx(fw); 
            if handpos and handpos[i] is not None: e, w = ik(sh, np.asarray(handpos[i], float), UA, FA, T@V(sd*.6, -1, -.2)); A1 = aim(sh, e, T@V(0, 1, 0)); A2 = aim(e, w, T@V(0, 1, 0))
            else: e = sh+A@V(0, 0, -UA); A1 = A; A2 = A@rx(el); w = e+A2@V(0, 0, -FA)
            st("ua"+k, A1, sh); st("fa"+k, A2, e); hr = hands[i]; st("hand"+k, (np.asarray(handrot[i]) if handrot and handrot[i] is not None else A2@(rx(hr) if np.isscalar(hr) else np.asarray(hr)))@rz(sd*70), w); s.wr[k] = w
        nk = H+T@V(0, .03, 1.02); yw, pt, rl = head; s.hd.location = nk+T@V(0, .02, .19); s.hd.rotation_quaternion = Matrix((T@rz(yw)@rx(-pt)@ry(rl)).tolist()).to_quaternion(); return s
    def _drape(s, legs, wind, T):
        """허벅지와 무릎이 천 앞뒤를 밀고, 무릎 아래로는 곧게 늘어짐. wind: (세기 x, y, 시각)"""
        from scipy.ndimage import gaussian_filter
        nt, na = 150, 260; v = s.cv.reshape(nt, na, 3).copy()
        if wind is not None: wx, wy, t = wind; x, y, z = v[..., 0], v[..., 1], v[..., 2]; q = np.clip((.45-z)/1.1, 0, 1)[..., None]; W = T.T@np.array([wx, wy, 0.]); L = np.hypot(wx, wy); fl = np.sin(z*7+t*9.5+np.arctan2(y, x)*2)*.35+np.sin(z*13+t*15+x*8)*.18; v = v+q**1.5*(W[None, None]*(1+fl[..., None])*.34+np.array([0, 0, 1.])*(L*.16)*q)
        x, y, z = v[..., 0], v[..., 1], v[..., 2]; F_ = np.zeros((nt, na)); B_ = np.zeros((nt, na)); front = y > -.012
        for a, b in legs:
            u = np.clip((a[2]-z)/max(1e-3, a[2]-b[2]), 0, 1); ax = a[0]+(b[0]-a[0])*u; ay = a[1]+(b[1]-a[1])*u; w = np.sqrt(np.clip(1-((x-ax)/.13)**2, 0, 1)); on = np.clip((a[2]+.08-z)/.10, 0, 1)*w; F_ = np.maximum(F_, np.where(front, (ay+.088-y)*on, 0)); B_ = np.maximum(B_, np.where(~front, (y-ay+.088)*on, 0))
        g = lambda q: np.maximum(gaussian_filter(q, (7, 9), mode=("nearest", "wrap"))*1.12, q*.92); v[..., 1] = y+g(np.maximum(F_, 0))-g(np.maximum(B_, 0))
        s.o["cloth"].data.vertices.foreach_set("co", v.reshape(-1, 3).astype(np.float32).ravel()); s.o["cloth"].data.update()
    def _wind(s, wind, T):
        for k in ("scarfe0", "scarfe1"):
            if k not in s.o: continue
            v0, q = s.ends[k]; v = v0
            if wind is not None: wx, wy, t = wind; W = T.T@np.array([wx, wy, 0.]); L = np.linalg.norm(W)+1e-6; n_ = np.cross(W/L, [0, 0, 1.]); ln = v0[0, 2]-v0[:, 2]; a = np.clip(L*1.25, 0, 1.35)*np.clip(q*3, 0, 1)**.7; v = v0.copy(); v[:, 2] = v0[0, 2]-ln*np.cos(a); v = v+(W/L)[None]*(ln*np.sin(a))[:, None]+n_[None]*(.055*L*q*np.sin(q*8-t*13+(k == "scarfe1")))[:, None]+np.array([0, 0, 1.])[None]*(.05*L*q*np.sin(q*6-t*11))[:, None]
            s.o[k].data.vertices.foreach_set("co", v.astype(np.float32).ravel()); s.o[k].data.update()
def walk(ph, st=STRIDE, hip=1.52, lift=.16):
    """자기 시간으로 앞으로 걷는 한 걸음 주기 ph(0~1). 반환: 발 좌표(몸 기준), 골반 높이, 몸 이동량(주기당 2보)"""
    out = []
    for o in (0., .5):
        p = (ph+o) % 1
        if p < .62: y = st*(.5*1.24-(p/.62)*1.24)*.806; z = 0; a = 0
        else: q = (p-.62)/.38; e = q*q*(3-2*q); y = st*(-.62+1.24*e)*.806; z = lift*math.sin(math.pi*q); a = 28*math.sin(math.pi*q)*(1-q)*-1
        out.append((y, (z, a)))
    (y1, l1), (y2, l2) = out; return ((.13, y1, l1, 0), (-.13, y2, l2, 0)), hip+.025*math.cos(ph*4*math.pi), st*2*ph
