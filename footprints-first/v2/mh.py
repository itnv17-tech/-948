"""MakeHuman(CC0) 기본 메시를 numpy로 다루기: 체형 타깃, 표정, 뼈대 포즈(LBS), 옷/머리 맞춤.
좌표: Blender(m, Z 위, 사람은 -Y를 바라봄)."""
import os, json, gzip, math, numpy as np
MP = os.environ.get("MPFB", "/home/user/makehumancommunity/mpfb2/src/mpfb/data")
MHD = os.environ.get("MHDATA", "/tmp/claude-0/s/714883498024/scratchpad/mh/x/usr/share/makehuman/data")
_c = {}
def _cv(v): v = np.asarray(v, np.float64); return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)*.1
def base():
    if "base" in _c: return _c["base"]
    V, T, F, FT, G = [], [], [], [], []; g = ""
    for l in open(f"{MP}/3dobjs/base.obj"):
        p = l.split()
        if not p: continue
        if p[0] == "v": V.append([float(x) for x in p[1:4]])
        elif p[0] == "vt": T.append([float(x) for x in p[1:3]])
        elif p[0] == "g": g = p[1]
        elif p[0] == "f": q = [a.split("/") for a in p[1:]]; q = q+[q[-1]]*(4-len(q)); F.append([int(a[0])-1 for a in q]); FT.append([int(a[1])-1 for a in q]); G.append(g)
    _c["base"] = (np.array(V), np.array(T), np.array(F), np.array(FT), np.array(G)); return _c["base"]
def target(name):
    if name in _c: return _c[name]
    d = np.zeros((len(base()[0]), 3))
    for l in gzip.open(f"{MP}/targets/{name}.target.gz", "rt"):
        if l[0] == "#" or not l.strip(): continue
        p = l.split(); d[int(p[0])] = [float(x) for x in p[1:4]]
    _c[name] = d; return d
def rot(axis, a):
    a = math.radians(a); x, y, z = np.asarray(axis, float)/np.linalg.norm(axis); c, s = math.cos(a), math.sin(a); C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
def between(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); v = np.cross(a, b); c = a@b
    if c < -.9999: return rot(np.cross(a, [1, 0, .1]), 180)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
class Body:
    def __init__(s, targets):
        V, s.T, s.F, s.FT, s.G = base(); V = V.copy()
        for n, w in targets.items(): V += w*target(n)
        s.raw = V; s.v = _cv(V); R = json.load(open(f"{MP}/rigs/standard/rig.default.json")); s.R = R = R.get("bones", R); s.names = []
        def add(n):
            if n in s.names: return
            if R[n]["parent"]: add(R[n]["parent"])
            s.names.append(n)
        for n in R: add(n)
        s.ix = {n: i for i, n in enumerate(s.names)}; s.par = [s.ix[R[n]["parent"]] if R[n]["parent"] else -1 for n in s.names]
        def J(e):
            if e["strategy"] == "CUBE": return s.v[np.unique(s.F[s.G == e["cube_name"]])].mean(0)
            if e["strategy"] == "VERTEX": return s.v[e["vertex_index"]]
            return s.v[e["vertex_indices"]].mean(0)
        s.head = np.array([J(R[n]["head"]) for n in s.names]); s.tail = np.array([J(R[n]["tail"]) for n in s.names])
        if "W" not in _c:
            W = np.zeros((len(V), len(s.names)), np.float32); w = json.load(open(f"{MP}/rigs/standard/weights.default.json"))["weights"]
            for n, l in w.items():
                if n in s.ix and l: a = np.array(l); W[a[:, 0].astype(int), s.ix[n]] = a[:, 1]
            z = W.sum(1) < 1e-6; W[z, s.ix["root"]] = 1; _c["W"] = W/W.sum(1, keepdims=True)
        s.W = _c["W"]; s.R0 = {}; s.move = np.zeros(3); s.solve()
    def solve(s):
        n = len(s.names); s.M = np.zeros((n, 3, 3)); s.t = np.zeros((n, 3))
        for i, nm in enumerate(s.names):
            r = s.R0.get(nm, np.eye(3)); p = s.par[i]; M, t = (s.M[p], s.t[p]) if p >= 0 else (np.eye(3), s.move); h = s.head[i]
            s.M[i] = M@r; s.t[i] = M@(h-r@h)+t
    def pose(s, d, move=(0, 0, 0)):
        """d: 뼈 -> 회전 목록 [(축, 각도), ...] (정지 자세의 세계 축 기준)"""
        s.R0 = {}; s.move = np.asarray(move, float)
        for k, l in d.items():
            m = np.eye(3)
            for ax, a in (l if isinstance(l, list) else [l]): m = rot(ax, a)@m
            s.R0[k] = m
        s.solve(); return s
    def at(s, bone, end="head"): i = s.ix[bone]; return s.M[i]@(getattr(s, end)[i])+s.t[i]
    def limb(s, up, lo, end, goal, pole):
        """팔다리 IK: up(위쪽 뼈 첫 마디), lo(아래쪽 뼈 첫 마디), end(손목/발목)를 goal로. pole은 관절이 향할 쪽"""
        goal = np.asarray(goal, float); pole = np.asarray(pole, float); a = s.at(up); b = s.at(lo); c = s.at(end); l1 = np.linalg.norm(b-a); l2 = np.linalg.norm(c-b); d = goal-a; L = np.linalg.norm(d); L2 = min(L, (l1+l2)*.9995); d /= L
        x = (l1*l1-l2*l2+L2*L2)/(2*L2); h = math.sqrt(max(0, l1*l1-x*x)); p = pole-(pole@d)*d; p /= np.linalg.norm(p)+1e-9; k = a+d*x+p*h; e = a+d*L2
        i = s.ix[up]; P = s.M[s.par[i]]; r = between(b-a, k-a); s.R0[up] = P.T@r@P@s.R0.get(up, np.eye(3)); s.solve()
        i = s.ix[lo]; P = s.M[s.par[i]]; r = between(s.at(end)-s.at(lo), e-s.at(lo)); s.R0[lo] = P.T@r@P@s.R0.get(lo, np.eye(3)); s.solve(); return s
    def orient(s, bone, M):
        """뼈의 세계 방향을 정지 자세 대비 회전행렬 M으로 고정"""
        i = s.ix[bone]; s.R0[bone] = s.M[s.par[i]].T@M; s.solve(); return s
    def skin(s, v, W):
        v = np.asarray(v, float); o = np.zeros_like(v)
        for i in np.nonzero(W.max(0) > 1e-4)[0]: o += W[:, i:i+1]*(v@s.M[i].T+s.t[i])
        return o
    def part(s, g="body"):
        """그룹 면만 추려서 (정점, 면, uv, 면uv, 가중치, 원본번호)"""
        m = s.G == g if isinstance(g, str) else np.isin(s.G, g); f = s.F[m]; ft = s.FT[m]; u, inv = np.unique(f, return_inverse=True); ut, it = np.unique(ft, return_inverse=True)
        return s.v[u], inv.reshape(-1, 4), s.T[ut], it.reshape(-1, 4), s.W[u], u
    def fit(s, folder, name):
        """mhclo 옷/머리/눈썹을 체형에 맞춤 -> (정점, 면, uv, 면uv, 가중치)"""
        z = np.load(f"{MHD}/{folder}/{name}.npz", allow_pickle=True); sc = np.ones(3); rows = []; on = False
        for l in open(f"{MHD}/{folder}/{name}.mhclo"):
            p = l.split()
            if not p or p[0][0] == "#": continue
            if p[0] in ("x_scale", "y_scale", "z_scale"): k = "xyz".index(p[0][0]); sc[k] = abs(s.raw[int(p[1]), k]-s.raw[int(p[2]), k])/float(p[3])
            elif p[0] == "verts": on = True
            elif on:
                if p[0].isdigit():
                    if len(p) == 1: rows.append([int(p[0])]*3+[1., 0, 0, 0, 0, 0])
                    elif len(p) >= 9: rows.append([int(a) for a in p[:3]]+[float(a) for a in p[3:9]])
                elif p[0] in ("weights", "delete_verts"): on = False
        a = np.array(rows, float); ii = a[:, :3].astype(int); w = a[:, 3:6]; v = (s.raw[ii]*w[..., None]).sum(1)+a[:, 6:9]*sc; n = len(z["coord"]); assert len(v) >= n, (len(v), n)
        W = (s.W[ii]*np.clip(w, 0, 1)[..., None]).sum(1); W /= W.sum(1, keepdims=True)
        return _cv(v)[:n], z["fvert"].astype(int), z["texco"].astype(float), z["fuvs"].astype(int), W[:n]
RACE = "asian"
def macro(age="young", g="female", w=1., **k):
    u = f"macrodetails/universal-{g}-{age}-averagemuscle-averageweight"; return {f"macrodetails/{RACE}-{g}-{age}": w, u: w}
def woman(extra=None):
    """33살 관측원"""
    d = {}
    for a, w in (("young", .86), ("old", .14)):
        for k, x in macro(a).items(): d[k] = d.get(k, 0)+x*w
    d["macrodetails/proportions/female-young-averagemuscle-averageweight-idealproportions"] = .55
    d.update({"head/head-oval": .35, "cheek/l-cheek-bones-incr": .25, "cheek/r-cheek-bones-incr": .25, "cheek/l-cheek-volume-decr": .35, "cheek/r-cheek-volume-decr": .35, "arms/l-upperarm-shoulder-muscle-decr": 1., "arms/r-upperarm-shoulder-muscle-decr": 1., "torso/torso-scale-horiz-decr": .75, "arms/l-upperarm-fat-decr": .5, "arms/r-upperarm-fat-decr": .5})
    d.update(extra or {}); return d
def child(extra=None):
    d = {}
    for a, w in (("child", .78), ("baby", .22)):
        for k, x in macro(a).items(): d[k] = d.get(k, 0)+x*w
    d.update(extra or {}); return d
E_ = "expression/units/asian/"
def face(open_=0, brow=0, inner=0, mouth=0, close=0, corner=0, down=0, press=0, slit=0):
    d = {}
    for s in ("left", "right"): d.update({f"{E_}eye-{s}-opened-up": open_, f"{E_}eyebrows-{s}-up": brow, f"{E_}eyebrows-{s}-inner-up": inner, f"{E_}eye-{s}-closure": close, f"{E_}eyebrows-{s}-down": down, f"{E_}eye-{s}-slit": slit})
    d.update({f"{E_}mouth-open": mouth, f"{E_}mouth-corner-puller": corner, f"{E_}mouth-compression": press}); return {k: v for k, v in d.items() if v}
FEAR = face(open_=.75, inner=.8, brow=.25, mouth=.22)
