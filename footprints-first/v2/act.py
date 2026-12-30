"""자세와 동작"""
from people import *
FOOTZ = .8164
def yawm(a): return mh.rot((0, 0, 1), a)
class Actor:
    def __init__(s, outfit="hood", expr=None, targets=None, scarf=(.42, .018, .014), **k):
        s.tg0 = targets or mh.woman({}); s.P = Person(targets or mh.woman(expr or {}), outfit, scarf=scarf, **k); s.B = s.P.B; f = s.B.v[s.B.F[s.B.G == "body"].ravel()]; s.fz = -f[:, 2].min()-.003; s.root = s.P.root
    def place(s, x, y, z=0., yaw=0.): s.root.location = (x, y, z+s.fz); s.root.rotation_euler = (0, 0, math.radians(yaw)); return s
    def base(s, arms=40, head=(0, 0, 0), spine=0, breath=0., move=(0, 0, 0), extra=None, look=(0, 0), twist=0, fing=22):
        """yaw 0이면 -Y를 봄. head = (yaw, pitch(+숙임), roll)"""
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); d = {"upperarm01.L": [(Y, arms), (X, -4)], "upperarm01.R": [(Y, -arms), (X, -4)], "spine03": [(X, spine*.5+breath*.7), (Z, twist*.5)], "spine02": [(X, spine*.5-breath*.4), (Z, twist*.5)], "neck01": [(X, head[1]*.35), (Z, head[0]*.35), (Y, head[2]*.4)], "head": [(Y, head[2]*.6), (X, head[1]*.65), (Z, head[0]*.65)], "shoulder01.L": (Y, -breath*1.2), "shoulder01.R": (Y, breath*1.2)}
        for q in "2345":
            for j in "123":
                for sd in "LR": d[f"finger{q}-{j}.{sd}"] = (Y, fing*(1 if sd == "L" else -1))
        d.update(extra or {}); s.P.pose(d, move); s.P.look(look); return s
    def feet(s, L, R, pole=(0, -1, .1)):
        """발목 목표(몸 좌표; 서 있을 때 발목 기준 이동량)와 발 피치"""
        for sd, g in (("L", L), ("R", R)):
            if g is None: continue
            r = s.B.head[s.B.ix["foot."+sd]]; s.B.limb("upperleg01."+sd, "lowerleg01."+sd, "foot."+sd, r+V(*g[:3]), pole); s.B.orient("foot."+sd, mh.rot((1, 0, 0), g[3] if len(g) > 3 else 0))
        return s
    def reach(s, sd, goal, pole=(0, .6, -1), hand=None):
        """손목을 몸 좌표 goal로"""
        s.B.limb("upperarm01."+sd, "lowerarm01."+sd, "wrist."+sd, goal, pole)
        if hand is not None: s.B.orient("wrist."+sd, hand)
        return s
    # ---- 손가락
    def _hand(s, sd):
        """정지 자세의 손: 손목, 손바닥 법선(굽히는 쪽), 손가락별 굽힘 축"""
        k = "_h"+sd
        if not hasattr(s, k):
            B = s.B; H = lambda n: B.head[B.ix[f"{n}.{sd}"]]; T = lambda n: B.tail[B.ix[f"{n}.{sd}"]]; w = H("wrist"); a = H("finger2-1")-w; b = H("finger5-1")-w; n = np.cross(a, b); n /= np.linalg.norm(n); c = (T("finger3-3")-H("finger3-1")); m = H("finger1-3")-(a+b)/2-w; n = n if n@m > 0 else -n; ax = {}
            for q in "2345": f = H(f"finger{q}-2")-H(f"finger{q}-1"); x = np.cross(f, n); ax[q] = x/np.linalg.norm(x)
            f = H("finger1-3")-H("finger1-1"); f /= np.linalg.norm(f); u = np.cross(f, n); u /= np.linalg.norm(u); setattr(s, k, (w, n, ax, f, u))
        return getattr(s, k)
    def fingers(s, sd, spec, thumb=(0, 0, 0, 0)):
        """spec: {손가락: (1, 2, 3마디 굽힘, 벌림)}; thumb: (굽힘축, 비틀림, 2마디, 3마디)"""
        w, n, ax, f, u = s._hand(sd)
        for q, a in spec.items():
            for j in range(3): r = mh.rot(ax[q], a[j]); s.B.R0[f"finger{q}-{j+1}.{sd}"] = (r@mh.rot(n, a[3]) if j == 0 and len(a) > 3 else r)
        s.B.R0[f"finger1-1.{sd}"] = mh.rot(n, thumb[1])@mh.rot(u, thumb[0]); [s.B.R0.__setitem__(f"finger1-{j}.{sd}", mh.rot(u, thumb[j])) for j in (2, 3)]; s.B.solve(); return s
    GRIP = {"2": (46, 48, 18), "3": (56, 60, 22), "4": (66, 72, 30), "5": (68, 76, 32)}
    def _penfit(s, sd, gap):
        """연필 잡는 엄지 각도를 풀고, 손목 기준 연필 끝/방향을 구함"""
        k = f"_g{sd}{gap}"
        if not hasattr(s, k):
            from scipy.optimize import minimize
            keep = dict(s.B.R0), s.B.move.copy(); s.B.R0 = {}; s.B.move = np.zeros(3); s.fingers(sd, s.GRIP); w, n, ax, f, u = s._hand(sd); idx = s.B.at(f"finger2-3.{sd}", "tail"); mid = s.B.at(f"finger3-3.{sd}", "tail"); side = np.cross(ax["2"], n); tip2 = idx+n*.0; goal = idx*.75+mid*.25+n*(gap)
            def J(x): s.fingers(sd, s.GRIP, x); t = s.B.at(f"finger1-3.{sd}", "tail"); return 1e4*((t-goal)**2).sum()+2e-5*(np.square(x)*[1, 1, 2, 2]).sum()+.002*max(0, -x[2])**2+.002*max(0, -x[3])**2
            best = min((minimize(J, x0, method="Nelder-Mead", options=dict(maxiter=600, xatol=.1, fatol=1e-5)) for x0 in ((10, 0, 10, 10), (30, 30, 20, 20), (30, -30, 20, 20))), key=lambda r: r.fun); s.fingers(sd, s.GRIP, best.x); th = s.B.at(f"finger1-3.{sd}", "tail"); G = (idx+th)/2; kn = s.B.at(f"finger2-1.{sd}"); web = kn+(s.B.at(f"finger1-2.{sd}")-kn)*.30-n*.004; d = web-G; d /= np.linalg.norm(d); hd = s.B.at(f"finger3-1.{sd}")-w; hd /= np.linalg.norm(hd); s.B.R0, s.B.move = keep; s.B.solve(); setattr(s, k, (best.x, G-w, d, hd, np.linalg.norm(th-goal)))
        return getattr(s, k)
    def pen(s, sd, tip, D=None, H=None, ext=.030, gap=.010, pole=None):
        """연필 끝이 tip(몸 좌표)에 오도록 손과 팔을 놓음. 반환: 연필 방향(몸 좌표)"""
        m = 1 if sd == "L" else -1; th, G, d, hd, err = s._penfit(sd, gap); D = V(*(D or (m*.42, .42, .80))); H = V(*(H or (-m*.62, -.76, -.10))); D = D/np.linalg.norm(D)
        def fr(a, b): b = b-a*(a@b); b /= np.linalg.norm(b); return np.stack([a, b, np.cross(a, b)], 1)
        R = fr(D, H)@fr(d, hd).T; s.reach(sd, np.asarray(tip, float)-R@(G-d*ext), pole or (m*.9, .7, -.5), R); s.fingers(sd, s.GRIP, th); return D
    def hold(s, sd, p, F, N, curl=(40, 45, 25), thumb=(20, 20, 20, 20), pole=None, off=.030, spread=0., tips=False):
        """손바닥이 N을 향하고 손가락이 F를 향하게 해서 p를 잡거나 짚음 (몸 좌표)"""
        w, n, ax, f, u = s._hand(sd); B = s.B; kn = (B.head[B.ix[f"finger2-1.{sd}"]]+B.head[B.ix[f"finger4-1.{sd}"]])/2; hd = kn-w; hd /= np.linalg.norm(hd); F = np.asarray(F, float); N = np.asarray(N, float); sp = {q: (*curl, (int(q)-3.5)*spread) for q in "2345"}
        def fr(a, b): a = a/np.linalg.norm(a); b = b-a*(a@b); b /= np.linalg.norm(b); return np.stack([a, b, np.cross(a, b)], 1)
        gp = kn-w+n*off
        if tips: keep = dict(B.R0), B.move.copy(); B.R0 = {}; B.move = np.zeros(3); s.fingers(sd, sp, thumb); gp = (B.at(f"finger2-3.{sd}", "tail")+B.at(f"finger3-3.{sd}", "tail"))*.3+B.at(f"finger1-3.{sd}", "tail")*.4-w; B.R0, B.move = keep; B.solve()
        R = fr(F, N)@fr(hd, n).T; m = 1 if sd == "L" else -1; s.reach(sd, np.asarray(p, float)-R@gp, pole or (m*.9, .7, -.5), R); s.fingers(sd, sp, thumb); return s
    def let_go(s, sd, w, grab):
        """grab()이 놓은 손을 지금의 기본 자세로 w만큼 되돌림 (0=잡고 있음, 1=팔을 내림). 물건을 놓는 동작에 씀"""
        from scipy.spatial.transform import Rotation as Q, Slerp
        B = s.B; f = [n for n in B.names if n.startswith("finger") and n.endswith("."+sd)]; get = lambda: (B.at("wrist."+sd), B.M[B.ix["wrist."+sd]].copy(), B.at("lowerarm01."+sd)-(B.at("upperarm01."+sd)+B.at("wrist."+sd))/2, {n: B.R0.get(n, np.eye(3)) for n in f}); mix = lambda a, b: Slerp([0, 1], Q.from_matrix(np.stack([a, b])))(w).as_matrix()
        a = get(); grab()
        if w <= 0: return s
        b = get(); s.reach(sd, b[0]*(1-w)+a[0]*w, b[2]*(1-w)+a[2]*w, mix(b[1], a[1])); [B.R0.__setitem__(n, mix(b[3][n], a[3][n])) for n in f]; B.solve(); return s
    # ---- 표정 바꾸기
    def exprs(s, *ex):
        """표정 여러 개를 준비: expr(무게들)로 섞음"""
        s.ex = []; P = s.P; keep = P.B; tg = s.tg0
        for e in ex:
            b = mh.Body({**tg, **e}); d = {}; v = b.part()[0]; d["body"] = v; d["eyes"] = b.fit("eyes/high-poly", "high-poly")[0]; d["teeth"] = b.fit("teeth/teeth_base", "teeth_base")[0]
            d["brow"] = brows(b, e)[0]; d["eyelashes02"] = b.fit("eyelashes/eyelashes02", "eyelashes02")[0]
            s.ex.append(d)
        return s
    def expr(s, *w):
        for k in s.ex[0]:
            if k in s.P.parts: s.P.parts[k][0] = sum(a*d[k] for a, d in zip(w, s.ex))
        return s
    def done(s): s.P.update(); return s
    def world(s, p): return np.array(s.root.matrix_basis@Vector(p)) if False else yawm(math.degrees(s.root.rotation_euler[2]))@np.asarray(p, float)+np.array(s.root.location)
    def local(s, p): return yawm(-math.degrees(s.root.rotation_euler[2]))@(np.asarray(p, float)-np.array(s.root.location))
    def walk(s, ph, stride=.62, arms=38, width=.055, **k):
        """앞(-Y)으로 걷기. ph: 걸음 주기(2보). width: 발을 가운데로 모으는 폭"""
        f = []; g = min(1., stride/.35)
        for o, sx in ((0., -1), (.5, 1)):
            p = (ph+o) % 1
            if p < .6: y = lerp(-stride*.5*1.2, stride*.5*1.2, p/.6); z = 0; a = 0 if p < .42 else (p-.42)/.18*22
            else: q = (p-.6)/.4; e = q*q*(3-2*q); y = lerp(stride*.5*1.2, -stride*.5*1.2, e); z = .10*math.sin(math.pi*q)**.8; a = 22*(1-q)**2-10*math.sin(math.pi*q)*q
            f.append((sx*width, y, z*g, a*g))
        sw = math.sin(ph*2*math.pi); X = (1, 0, 0); s.base(arms, move=(.012*math.sin(ph*2*math.pi+.5), 0, -.022+.014*math.cos(ph*4*math.pi)), extra={"upperarm01.L": [((0, 1, 0), arms), (X, 13*sw*g)], "upperarm01.R": [((0, 1, 0), -arms), (X, -13*sw*g)], **k.pop("extra", {})}, **k); return s.feet(*f)
    def desk(s, h=.45, breath=0., head=(0, 12, 0), look=(0, 0), spine=10, hands=((.16, -.40, .80), (-.16, -.38, .80)), reach=True, hrot=(None, None), **k):
        """의자에 앉아 책상에 팔을 올림 (몸 좌표, -Y가 앞)"""
        dz = -(s.B.head[s.B.ix["upperleg01.L"]][2]+s.fz)+h+.085; s.base(30, head, spine, breath, (0, 0, dz), look=look, **k); s.feet((-.03, -.36, 0, 0), (.03, -.42, 0, 0), (0, -1, .6))
        if reach:
            for sd, g, m, p in (("L", hands[0], mh.rot((0, 0, 1), -28)@mh.rot((0, 1, 0), 46), (1, .8, -.7)), ("R", hands[1], mh.rot((0, 0, 1), 28)@mh.rot((0, 1, 0), -46), (-1, .8, -.7))): s.reach(sd, V(*g)-V(0, 0, s.fz), p, hrot[0 if sd == "L" else 1] if hrot[0 if sd == "L" else 1] is not None else m)
        return s
    def sit(s, breath=0., head=(0, 6, 0), look=(0, 0), knees=.40, hug=True, spine=16):
        """바닥에 앉아 무릎을 끌어안음. 등은 +Y쪽 벽"""
        dz = -(s.B.head[s.B.ix["upperleg01.L"]][2]+s.fz)+.115; s.base(30, head, spine, breath, (0, 0, dz), look=look); a = s.B.head[s.B.ix["foot.L"]]; az = 0
        s.feet((-.02, -.47, 0, 0), (.02, -.44, 0, 0), (0, -.35, 1))
        if hug: k = (s.B.at("lowerleg01.L")+s.B.at("lowerleg01.R"))/2; s.reach("L", k+V(.03, -.115, -.10), (1, .2, -.3), mh.rot((0, 0, 1), -62)@mh.rot((0, 1, 0), 25)); s.reach("R", k+V(-.05, -.100, -.135), (-1, .2, -.3), mh.rot((0, 0, 1), 58)@mh.rot((0, 1, 0), -25))
        return s
