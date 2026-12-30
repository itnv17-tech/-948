"""마지막: 만드는 사람, 눈보라, 아침, 크레용"""
from shots3 import *
def old_woman(extra=None):
    """쉰아홉"""
    d = {}
    for a, w in (("young", .18), ("old", .82)):
        for k, x in mh.macro(a).items(): d[k] = d.get(k, 0)+x*w
    d.update({"arms/l-upperarm-shoulder-muscle-decr": 1., "arms/r-upperarm-shoulder-muscle-decr": 1., "torso/torso-scale-horiz-decr": .6}); d.update(extra or {}); return d
def old_actor(**k):
    import people as pp; return Actor("sweater", targets=old_woman(), scarf=None, hide_head=True, skin=pp.skin_mat((.95, .74, .62), "old_lightskinned_female_diffuse2", name="oldskin"), **k)
def armsonly(A, sd="R"):
    """몸통과 반대 팔 없이 한 팔만 (몸이 화면을 가리는 클로즈업용)"""
    for k in ("suit", "body"):
        _, W, o = A.P.parts[k]; w = W[:, [A.B.ix[n] for n in A.B.names if n.startswith(("upperarm", "lowerarm", "wrist", "finger", "metacarpal")) and n.endswith(sd)]].sum(1); g = o.vertex_groups.new(name="arm"); g.add([int(i) for i in np.nonzero(w > .5)[0]], 1., "REPLACE"); m = o.modifiers.new("arm", "MASK"); m.vertex_group = "arm"; o.modifiers.move(len(o.modifiers)-1, 0)
    A.P.parts["shoes"][2].hide_render = True; return A
def surf(x, y, side=1):
    """발 윗면의 높이 (발 좌표)"""
    from thing import foot_sdf; z = np.linspace(.23, .001, 460); P = np.stack([np.full(460, x), np.full(460, y), z], 1); i = np.argmax(foot_sdf(P, side) < 0); return float(z[i])
def stitches(parent, path, side=1, done=1., r=.00085, w=.0085, seed=0):
    """가죽을 맞대고 실로 꿰맨 자국: 골 + 비스듬한 땀"""
    m = mat("wax", (.62, .50, .30), .55, build=lambda n, p: n.set(p, "Normal", n.bump(n("ShaderNodeTexWave", {"Vector": n.obj(), "Scale": 900.}, bands_direction="DIAGONAL").outputs[1], .5, .0006))); P = np.array([(x, y, surf(x, y, side)) for x, y in path]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); it = []; n = len(P); last = None
    for i in range(1, n-1):
        if i/n > done: break
        L = np.cross(T[i], [0, 0, 1.]); L /= np.linalg.norm(L); a = P[i]-L*w+T[i]*.003; b = P[i]+L*w-T[i]*.003; a[2] = surf(a[0], a[1], side); b[2] = surf(b[0], b[1], side); q = np.linspace(0, 1, 7)[:, None]; c = a+(b-a)*q; c[:, 2] = [surf(u[0], u[1], side) for u in c]; c[:, 2] += .0010*np.sin(q[:, 0]*np.pi)**.5-.0008; it.append((c, np.full(7, r))); last = b
    tubes("stz", it, m, 8, parent=parent, smooth=True); tubes("grv", [(P+V(0, 0, .0002), np.full(n, .0011))], mat("grv", (.004, .003, .003), .9), 8, parent=parent); return last, m
def leather():
    """밝은 곳에서 본 그것의 살: 기름 먹인 검은 가죽과 나무"""
    def b(n, p):
        co = n.obj(); g = n.noise(26, 5, .6, .5, co=co); f = n("ShaderNodeTexVoronoi", {"Vector": co, "Scale": 460.}, feature="DISTANCE_TO_EDGE").outputs[0]; wr = n.noise(70, 5, .7, .8, co=n.map(co, (1, .35, 1))); n.set(p, "Base Color", n.mix(g, (.020, .013, .010), (.075, .046, .030))); n.set(p, "Roughness", n.math("ADD", .30, n.math("MULTIPLY", g, .25))); n.set(p, "Normal", n.bump(n.math("ADD", n.math("MULTIPLY", n.math("MINIMUM", f, .10), 3.), n.math("MULTIPLY", wr, 1.2)), .55, .0016))
    return mat("leather", rough=.4, spec=.5, build=b, coat=.12)
def ankle(parent, br):
    """아직 다리에 잇지 않은 발: 발목 자리에 쇠 이음쇠와 고리"""
    c = (0, -.212, 0); st_ = mat("fit", (.32, .30, .28), .34, 1., build=lambda n, p: n.set(p, "Roughness", n.math("ADD", .22, n.math("MULTIPLY", n.noise(60, 4, .7, co=n.obj()), .30)))); lathe("collar", [(.0385, .082), (.0425, .083), (.0432, .088), (.0432, .102), (.0420, .107), (.0355, .1085), (.0335, .1055), (.0140, .1055), (.0136, .110), (.0110, .112), (.0100, .128), (.0085, .131), (.0001, .131)], st_, c, n=56, parent=parent, scale=(.80, 1, 1))
    q = np.linspace(0, 2*np.pi, 33); tubes("eye", [(np.stack([np.cos(q)*.0125, 0*q+c[1], .1440+np.sin(q)*.0125], 1), np.full(33, .0034))], st_, 12, parent=parent, smooth=True)
    for k in range(6): a = math.pi/6+k*math.pi/3; sphere("rv2", (.80*.0428*math.cos(a), c[1]+.0428*math.sin(a), .0950), .0034, br, 12, parent=parent)
def bench(page="log_l_old", day=1.):
    """스물여섯 해 뒤의 같은 책상, 같은 창"""
    room(time_=(16, 20, 0), hang=5, props=False, dirt=.7); world((.10*day, .16*day, .27*day)); sn = snow_mat(); Field(range(1, 1), pair=False).build(sn, strip=.08, ys=(0, 40)); surround(500); light("AREA", (1.7, 1.6, 2.3), 60*day, (.55, .74, 1.), 1.4, (1.7, -.4, DESK[4]))
def S34():
    """발자국이 먼저 왔다. 나머지를 만드는 데 스물여섯 해"""
    bench(); z = DESK[4]; D = 8.6; m = leather(); g = obj("footg", None, (1.60, -.44, z+.001), (0, 0, math.radians(-64))); br = mat("rivet", (.55, .36, .12), .28, 1.); v_, f_ = thing.blob_mesh(lambda p: np.maximum(thing.foot_sdf(p, 1), p[..., 2]-.104), (-.10, -.29, -.004), (.10, .30, .13), .0032, None, None); f = mesh("bfoot", v_, f_, m); f.parent = g; ankle(g, br); path = [(.006+.016*math.sin(q*2.6), lerp(-.175, .075, q)) for q in np.linspace(0, 1, 27)]; last, wx = stitches(g, path, done=.80); from thing import TOES
    for x, L, r0, r1 in TOES:
        a = np.array([x*.62, -.005-abs(x)*.25, .024]); tip = np.array([x*1.95+.004, .275-(TOES[1][1]-L)*1.0, r1*.95]); [sphere("rv", (q[0], q[1], surf(q[0], q[1])-.0006), .0030, br, 12, scale=(1, 1, .55), parent=g) for q in (a+(tip-a)*.40, a+(tip-a)*.74)]
    sheet("page", (1.985, -.52, z+.002), .205, .285, pic("oldp", TX+"log_l_old.png", .9, .1), (0, 0, -.20), .05); lamp((2.50, -.42, z), .9, head=(-.26, -.06, .42), aim=(1.70, -.46, z), power=10); H = Thing(0., 0., scarf=False, cloth=False); [setattr(o, "hide_render", True) for k, o in H.o.items()]; H.hd.parent = None; H.hd.location = (2.17, -.155, z+.205); H.hd.rotation_quaternion = Vector((-.88, -.62, .16)).to_track_quat("Y", "Z"); [setattr(o, "hide_render", True) for o in (H.sp, H.gl)]
    lathe("spool", [(.0001, .05), (.018, .05), (.018, .046), (.011, .044), (.0125, .025), (.011, .006), (.018, .004), (.018, 0)], mat("sp", (.55, .44, .26), .6), (1.86, -.66, z), n=28); [cyl("tool", (1.98+k*.035, -.70-k*.012, z+.012), (2.04+k*.035, -.60-k*.012, z+.012), .009, wood("th", (.12, .05, .02), (.35, .18, .07), .4, 0), 14, r2=.007, smooth=True) for k in range(3)]; [cyl("tl2", (2.04+k*.035, -.60-k*.012, z+.012), (2.075+k*.035, -.54-k*.012, z+.012), .0022, mat("stl", (.5, .5, .52), .25, 1.), 10) for k in range(3)]
    A = armsonly(old_actor()); ca, sa = math.cos(math.radians(-64)), math.sin(math.radians(-64)); W = lambda p: V(1.60+p[0]*ca-p[1]*sa, -.44+p[0]*sa+p[1]*ca, z+.001+p[2]); s0 = W(last); st = dict(o=None); nd = obj("needle", None); nd.rotation_mode = "QUATERNION"; cyl("nd", (0, 0, 0), (0, 0, .062), .0008, mat("ndl2", (.75, .75, .76), .18, 1.), 10, parent=nd)
    def upd(t):
        pull = sm(.3, 2.3, t)*(1-sm(3.1, 4.5, t))+sm(5.2, 7.6, t); tip = s0+V(.016, -.012, .010)+V(.10, -.055, .125)*pull; A.place(1.67, -.90, FLOOR, 180).base(arms=40, spine=34, breath=.5*math.sin(t*1.6)); A.hold("L", A.local(V(1.56, -.76, z+.03)), (.35, -.90, -.20), (0, -.1, -1), curl=(24, 30, 20), off=.02); d = yawm(180)@A.pen("R", A.local(tip), ext=.026, gap=.006); A.done(); nd.location = tip; nd.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
        if st["o"]: bpy.data.objects.remove(st["o"], do_unlink=True)
        q = np.linspace(0, 1, 24)[:, None]; e = tip+V(*d)*.060; sg = V(0, 0, -.030*(1-pull)-.004); P = s0*(1-q)+e*q+sg*np.sin(q*np.pi); P[:, 2] = np.maximum(P[:, 2], z+.004); st["o"] = tubes("thr", [(P, np.full(24, .0007))], wx, 6, smooth=True)
    return dict(dur=D, mode="anim", step=2, more=list(range(84, 98)), upd=upd, cam=lambda t: dict(loc=PUSH((1.24, -.90, z+.33), (1.17, -.98, z+.39), t, D), to=PUSH((1.66, -.42, z+.045), (1.74, -.40, z+.085), t, D), lens=34, dof=(1.62, -.45, z+.06), fstop=2.8), spp=36, w=1440)
def S35():
    """목소리를 남긴다: 무서워하지 마. 나야."""
    room(time_=(16, 20, 0), hang=2, lamp_on=.8, stove_on=.7, rec=(0, .5, False), chairpos=((1.2, -1.6, FLOOR), .6), dirt=.7); world((.05, .08, .14)); z = DESK[4]; st = dict(g=None); light("AREA", (2.62, -.62, z+.55), 1.6, (1, .66, .36), .2, (2.3, -.35, z+.08)); light("AREA", (1.7, .5, 1.7), 9, (.55, .74, 1.), .6, (2.3, -.35, z+.08)); A = old_actor(); D = 5.0; c = V(2.30, -.40, z+.001); rz = -.10; R2 = np.array([[math.cos(rz), -math.sin(rz)], [math.sin(rz), math.cos(rz)]])
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] == "rec": [bpy.data.objects.remove(q, do_unlink=True) for q in list(o.children_recursive)]; bpy.data.objects.remove(o, do_unlink=True); break
    ribbon("old", [(1.84, -.16, z+.012), (1.93, -.24, z+.022), (1.99, -.33, z+.014), (1.985, -.44, z+.020), (1.955, -.55, z+.012), (1.96, -.66, z+.016)], .046, knitband("old", .56, .66, L=.62), .004, 1., 5, lat=(.85, .5, 0))
    def upd(t):
        if st["g"]: [bpy.data.objects.remove(q, do_unlink=True) for q in list(st["g"].children_recursive)]; bpy.data.objects.remove(st["g"], do_unlink=True)
        v = 1. if .95 < t < 1.95 or 2.35 < t < 3.5 else 0.; st["g"] = recorder(c, rz, -t*2.2*.055/.0661, .5, True, vu=-36+v*(26+18*talk(t, 1))+4*math.sin(t*31)); key = V(*(c[:2]+R2@V(-.090, -.128)), z+.099); lf = sm(.25, .8, t); p = key+V(.012, -.050, .020)*lf; A.place(2.16, -.98, FLOOR, 180).base(arms=40, spine=20); A.hold("R", A.local(p), (-.05, -.80, -.42), (0, -.42, -.90), curl=(16+6*lf, 30+4*lf, 18), thumb=(8, 26, 18, 20), tips=True); A.done()
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH((2.14, -.70, z+.60), (2.15, -.69, z+.57), t, D), to=(2.165, -.445, z+.06), lens=33, dof=(2.22, -.40, z+.09), fstop=2.8), spp=26, w=1280)
# ------------------------------------------------------------ 눈보라 속: 일곱 살의 밤
def path_(y, k=1.): return .55*k*math.sin(y*.16)
def storm(seed=5, n=130, x0=-3.0, x1=6.4):
    world((.0045, .0068, .0125)); ms = tree_mats(.9); rng = np.random.default_rng(seed); forest([(-26, 26, -14, 60)], n*3, seed, clear=lambda x, y: x0 < x < x1, H=(7, 13), mats=ms, hi=True)
def child_actor(expr=None, **k): return Actor("hood", targets=mh.child(expr or {}), **{"gloves": True, **k})
def windy(P, wind, t, k=1.):
    """사람 목도리 끝을 바람에 날림 (정지 자세에서 휘어 둠). 끝의 술도 함께. wind는 몸 좌표"""
    fr = P.rigid["fringe"][1].data if "fringe" in P.rigid else None
    if not hasattr(P, "_w0"):
        P._w0 = {n: P.parts[n][0].copy() for n in ("scarfend", "scarfback") if n in P.parts}
        if fr: a = np.zeros(len(fr.points)*3, np.float32); fr.points.foreach_get("position", a); P._f0 = a.reshape(-1, 3).astype(float)
    wx, wy = wind; L = math.hypot(wx, wy)+1e-6; w = V(wx/L, wy/L, 0); n_ = V(-w[1], w[0], 0)
    def blow(v0, top, mx): ln = np.clip(top-v0[:, 2], 0, None); q = ln/mx; a = np.clip(L*1.15*k, 0, 1.0)*np.clip(q*1.6, 0, 1)*(1+.22*np.sin(t*9)+.12*np.sin(t*17+1)); v = v0.copy(); v[:, 2] = np.where(ln > 0, top-ln*np.cos(a), v0[:, 2]); return v+w[None]*(ln*np.sin(a))[:, None]+n_[None]*(.09*L*q*np.sin(q*6-t*12))[:, None]+V(0, 0, 1)[None]*(.10*L*q*np.sin(q*7-t*10))[:, None]
    for n, v0 in P._w0.items():
        top = v0[:, 2].max()-(.10 if n == "scarfback" else 0); mx = np.clip(top-v0[:, 2], 0, None).max(); P.parts[n][0] = blow(v0, top, mx)
        if fr and n == "scarfback": fr.points.foreach_set("position", blow(P._f0, top, mx).astype(np.float32).ravel()); fr.update_tag()
def hdpos(T):
    M = Matrix.LocRotScale(T.root.location, T.root.rotation_euler.to_quaternion(), None)@Matrix.LocRotScale(T.hd.location, T.hd.rotation_quaternion, None); p = np.array(M@Vector((0, .07, 0))); return p, np.array(M@Vector((0, 1.07, 0)))-p
def track(f, D, n=33):
    """f(t) -> (등 위치, 방향). 미리 훑어 보간"""
    ts = np.linspace(0, D, n); Q = [f(a) for a in ts]; P = np.array([q[0] for q in Q]); A = np.array([q[1] for q in Q]); ip = lambda M, t: np.array([np.interp(t, ts, M[:, i]) for i in range(3)]); return lambda t: (ip(P, t), ip(A, t))
def stormfx(tr, k=.05, glow=.018, snow=.55, wind=(-1.2, -4.6, -1.3), n=26000, haze=((.006, .013, .030), 4., 8, .95), far=16.):
    def f(t): P, A = tr(t); return dict(haze=haze, beam=[dict(P=P, A=A, inner=14, outer=60, k=k, col=(1, .60, .26), far=far), dict(P=P, inner=None, k=glow, col=(1, .58, .24), far=far)], snow=dict(n=n, wind=wind, k=1., lights=[(P.tolist(), (1, .60, .26), snow)], amb=(.022, .032, .055), size=.0065, dt=.022))
    return f
class Duo:
    """등불 얼굴이 뒷걸음으로 앞장서고, 아이가 그 검지 하나를 쥐고 따라 걷는다. +Y로 나아감"""
    def __init__(s, frost=.35, gap=1.20, expr=None): s.T = Thing(frost, 1., strut=False); s.T.sethand("R", curls=((4, 7, 6), (26, 44, 34), (32, 50, 40), (36, 54, 42)), thumb=36, spread=1.4); s.C = child_actor(expr); s.gap = gap; s.v = .62
    def at(s, y, t, wind=(-.35, -.62), hold=1., bend=30, power=420.):
        cx, T, C = -.30, s.T, s.C; ph = y/(.36*2*1.24); windy(C.P, (-wind[0], -wind[1]), t); C.place(cx, y, -.05, 180).walk(ph % 1, .36, arms=34, head=(-6, -15+2*math.sin(t*2), 0), spine=4); st_ = .52; qp = -(y+s.gap)/(st_*2*1.24)
        ft, hip, _ = thing.walk(qp % 1, st_, 1.47, .12); ft = tuple((x, yy, (l[0]-.06 if not np.isscalar(l) else l-.06, l[1] if not np.isscalar(l) else 0), a) for x, yy, l, a in ft); base = V(.16, y+s.gap, 0); sway = 1.2*math.sin(qp*2*math.pi)
        g = V(cx+.17, y+.27, .905+.012*math.sin(ph*4*math.pi)); hr = thing.rx(20)@thing.ry(-8); q = s.T.fp["R"][0]; gb = V(-(g[0]-base[0]), -(g[1]-base[1]), g[2]); hp = gb-hr@thing.rz(70)@((q[1]+q[2])/2)
        T.lamp(1., power); T.pose(base, 180, feet=ft, hip=hip-.02, lean=bend, side=sway, arms=((8, 6, 10), (6, -2+4*math.sin(qp*2*math.pi), 8)), head=(10, 14, 0), handpos=(hp, None) if hold else None, handrot=(hr, None) if hold else None, wind=(*wind, t))
        if hold: P = T.finger("R", 0); a = yawm(-180)@((P[2]-P[1])/np.linalg.norm(P[2]-P[1])); N_ = V(1, -.15, 0); N_ = N_-a*(a@N_); F_ = np.cross(N_, a); F_ = F_ if F_[1] < 0 else -F_; C.hold("R", C.local((P[1]+P[2])/2), F_, N_, curl=(50, 84, 52), thumb=(30, 38, 34, 34), pole=(-1, .5, -.6), off=.021)
        C.done(); return hdpos(T)
def kidtrack(n=70, x=-.30, y0=-9): return [(x+(.07 if i % 2 else -.07), i*.36+y0, 0., 1 if i % 2 else -1) for i in range(n)]
def S36a():
    """먼 길을, 혼자"""
    storm(9, x0=-2.6, x1=3.0); D = 6.8; T = Thing(.45, 1.); v = 1.02; C = child_actor(); sn = snow_mat(); Y1 = D*v+6.2; Field(range(1, 1), pair=False).build(sn, strip=.06, ys=(-8, 26)); C.place(-.35, Y1, -.03, 6).base(arms=16, head=(0, -16, 0), spine=6).done(); m = tree_mats(.9)
    def upd(t): y = t*v; q = y/(.85*2*1.24)+.1; ft, hip, _ = thing.walk(q % 1, .85, 1.52, .17); ft = tuple((x, yy, (l[0]-.08 if not np.isscalar(l) else l-.08, l[1] if not np.isscalar(l) else 0), a) for x, yy, l, a in ft); T.lamp(1., 520.); T.pose((0, y, 0), 0, feet=ft, hip=hip-.02, lean=13, side=1.6*math.sin(q*2*math.pi), arms=((7, 10+12*math.sin(q*2*math.pi), 12), (7, 10-12*math.sin(q*2*math.pi), 12)), head=(4*math.sin(t*1.1), 6, 0), wind=(.30, -.66, t)); return hdpos(T)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH((1.35, -5.3, .80), (1.15, D*v-4.6, .92), t, D), to=PUSH((.12, 2.2, 1.96), (.05, D*v+3, 1.92), t, D), lens=23.5, dof=5.4, fstop=2.8), spp=26, w=1280, fx=lambda t, f=stormfx(track(upd, D), k=.045, wind=(.9, -4.8, -1.2)): dict(f(t), near=((3.6, 2.), (3.2, 3.), (2.7, 4.), (2.2, 5.))))
def S36b():
    """앞에서 본 얼굴: 등불. 손을 내민다"""
    storm(5, x0=-2.6, x1=3.0); D = 5.4; T = Thing(.40, 1., strut=False); C = child_actor(); Field(range(1, 1), pair=False, kids=kidtrack(28)).build(snow_mat(), strip=.06, ys=(-8, 26)); C.place(-.42, .0, -.05, 184)
    def upd(t): k = sm(.4, 3.4, t); h = sm(1.6, 3.9, t); hp = lerp(V(.42, .55, 1.05), V(.30, 1.02, 1.16), h); T.lamp(1., 420.); T.pose((.02, 2.05, -.05), 180, feet=((.16, .06, 0, 4), (-.16, -.10, 0, -4)), hip=1.50-.10*k, lean=12+24*k, arms=((8, 6, 10), (8, 2, 12)), head=(6*(1-k), 12+4*k, 5*k), handpos=(hp, None), handrot=(thing.rx(20+62*h)@thing.rz(-20*h), None), wind=(-.30, -.60, t)); windy(C.P, (.3, .62), t); C.base(arms=20, head=(-4, -20-3*k, 0), breath=.8*math.sin(t*2.2)); C.done(); return hdpos(T)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH((.62, -1.62, .98), (.54, -1.34, 1.00), t, D), to=PUSH((-.06, 1.9, 1.90), (-.08, 1.7, 1.78), t, D), lens=26, dof=3.3, fstop=2.8), spp=26, w=1280, fx=stormfx(track(upd, D), k=.022, glow=.008, wind=(-1.0, -4.4, -1.3)))
def S36d():
    """맞잡은 손"""
    storm(); D = 3.4; X = Duo(); Field(range(1, 1), pair=False, kids=kidtrack()).build(snow_mat(), strip=.06, ys=(-8, 26)); upd = lambda t: X.at(t*X.v*.8, t); c = lambda t: V(-.13, t*X.v*.8+.27, .905)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=c(t)+V(.86, -.30, .06), to=c(t)+V(0, .03, .045), lens=50, dof=.91, fstop=2.4), spp=30, w=1280, fx=stormfx(track(upd, D), k=.03, glow=.010))
def S36c():
    """손을 잡고, 눈보라 속을"""
    storm(); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == "MESH" and o.data.name.startswith("tree") and o.location.x > 3.5]          # 카메라 쪽 나무의 가지가 화면을 덮지 않게
    D = 6.0; X = Duo(); Field(range(1, 1), pair=False, kids=kidtrack()).build(snow_mat(), strip=.06, ys=(-8, 26), fine=[(-1.2, .6, -4, 7, .02)]); upd = lambda t: X.at(t*X.v, t)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(6.0, t*X.v+.25, 1.42), to=(-.1, t*X.v+.55, 1.48), lens=27.5, dof=6.1, fstop=2.8), spp=26, w=1280, fx=stormfx(track(upd, D)))
def S37():
    """아침. 발자국은 한 줄뿐"""
    D = 7.6; rng = np.random.default_rng(3); K = []; y = -3.2
    for i in range(100): sd = 1 if i % 2 else -1; cx = .30*math.sin(y*.33)+.12*math.sin(y*.9+1); K.append((cx+sd*.065+rng.normal(0, .012), y, 180+math.degrees(-math.atan(.10*math.cos(y*.33)))+rng.normal(0, 5)-sd*5, -sd)); y += .33+rng.normal(0, .02)
    day(5.0, 14, -.8, sun=(1, .74, .50), sky=(.13, .165, .235), soft=1.5); Field(range(1, 1), pair=False, kids=K, drift=.6).build(snow_mat(True), fine=[(-1.0, 1.1, -3.2, 1.6, .007), (-.9, 1., 1.6, 7, .014)], ys=(-8, 34)); forest([(-30, 30, -4, 58)], 420, 12, clear=lambda x, y: abs(x-.2*math.sin(y*.3)) < 2.7+max(0, 5-y)*.55, H=(8, 14), mats=tree_mats(1.), hi=True)
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.62, -1.25, .52), (.95, -3.1, 2.15), t, D), to=PUSH((.02, 1.6, .02), (.0, 6.2, .45), t, D), lens=29, dof=PUSH((0, 1.2, 0), (0, 2.6, 0), t, D), fstop=4.), step=12, spp=48, fx=lambda t: dict(haze=((.26, .22, .21), 10, 40, .75)))
def S38():
    """크레용은 검은색뿐이었다"""
    D = 11.4; w = wood("tblw", (.16, .11, .07), (.36, .27, .18), .4, .3); planks("tb", (-.7, -.42, -.03), (1, 0, 0), (0, 1, 0), 1.4, .95, w, .30, .03, .001, 8, lens=(3, 4)); world((.20, .24, .28)); light("AREA", (-1.0, .7, 1.1), 24, (1, .95, .88), .6, (0, .05, 0)); W_, H_ = .30, .417; u0, v0 = 614/1080, 1-300/1500; m = pic("drw0", TX+"draw_f0.png", .9, .15); n = N(m); p = n.n.get("Principled BSDF"); uv = n.uv(); s_ = n("ShaderNodeSeparateXYZ", {0: uv}).outputs; dx = n.math("MULTIPLY", n.math("SUBTRACT", s_[0], u0), W_); dy = n.math("MULTIPLY", n.math("SUBTRACT", s_[1], v0), H_); an = n.math("ARCTAN2", n.math("MULTIPLY", dy, -1.), dx); an = n.math("MODULO", n.math("ADD", an, 2*math.pi), 2*math.pi); th = n("ShaderNodeValue").outputs[0]; rr = n.math("SQRT", n.math("ADD", n.math("MULTIPLY", dx, dx), n.math("MULTIPLY", dy, dy))); k = n.math("MULTIPLY", n.math("LESS_THAN", an, th), n.math("LESS_THAN", rr, .044)); n.set(p, "Base Color", n.mix(k, n.img(TX+"draw_f0.png", uv).outputs[0], n.img(TX+"draw_f1.png", uv).outputs[0])); sheet("dr", (0, -.07, .007), W_, H_, m, None, .0)
    cx, cy = (u0-.5)*W_, (v0-.5)*H_-.07; A = Actor("sweater", targets=mh.child(), scarf=None, hide_head=True); g = obj("crg", None); g.rotation_mode = "QUATERNION"; bk = mat("wax", (.012, .012, .013), .42); cyl("cr", (0, 0, .007), (0, 0, .064), .0050, mat("wrap", (.045, .045, .05), .7), 20, parent=g, smooth=True); cyl("ct", (0, 0, 0), (0, 0, .008), .0022, bk, 16, r2=.0046, parent=g, smooth=True); ribbon("new", [(-.44, -.40, .014), (-.37, -.26, .022), (-.285, -.13, .014), (-.255, -.02, .018), (-.265, .08, .012)], .046, knitband("new", .78, .89, L=.48), .004, 0., 4)
    def upd(t):
        q = np.clip((t-.5)/3.5, 0, 1); q = q+.010*math.sin(q*22)*q*(1-q)*4; a = 2*math.pi*1.06*q; th.default_value = min(a, 6.2832)+.02 if t > .5 else 0.; off = sm(4.1, 5.6, t); tip = V(cx+.0312*math.cos(a), cy-.0324*math.sin(a), .0085)+V(.16, -.22, .09)*off+V(0, 0, .02)*sm(4.05, 4.4, t); A.place(.06, -.335, -.60, 180).base(arms=30, spine=16, breath=.4*math.sin(t*2)); d = yawm(180)@A.pen("R", A.local(tip), ext=.022, gap=.012); A.hold("L", A.local(V(-.120, -.12, .018)), (.30, -.95, -.05), (0, 0, -1), curl=(12, 16, 10), off=.012); A.done(); g.location = tip; g.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
    def cam(t): k = sm(4.6, 10.6, t)**1.0; h = math.exp(lerp(math.log(.50), math.log(.042), k)); return dict(loc=(lerp(.0, cx, sm(3.5, 7, t)), lerp(cy-.125, cy, sm(3.5, 7.5, t))-h*.22, h), to=(lerp(.0, cx, sm(3.5, 7, t)), lerp(cy-.075, cy, sm(3.5, 7.5, t)), 0), lens=34, dof=h*1.02, fstop=4.)
    return dict(dur=D, segs=[(0, .45, 4), (.45, 5.7, 2), (5.7, 11.4, 8)], rep=[(5.7, 11.4)], q=(1440, 4), mode="mixa", anim=[(0, int(5.9*24)), (int(5.9*24), int(D*24)-1)], step=2, upd=upd, cam=cam, spp=28, w=1440)
