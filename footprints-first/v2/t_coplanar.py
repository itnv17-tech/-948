"""같은 평면에 겹쳐 놓인 두 면(렌더에서 까만 얼룩이 됨)을 찾음: python t_coplanar.py S14 S28 ..."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy, shots
from mathutils import Vector
from kit import reset
def faces():
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or len(o.data.polygons) > 4000: continue
        M = np.array(o.matrix_world); v = np.zeros(len(o.data.vertices)*3); o.data.vertices.foreach_get("co", v); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]
        for p in o.data.polygons:
            if p.area < 1e-4 or len(p.vertices) > 8: continue
            q = v[list(p.vertices)]; n = np.cross(q[1]-q[0], q[2]-q[0]); L = np.linalg.norm(n)
            if L > 1e-9: n = n/L; yield o, p.index, q, n, n@q[0]
def clip(a, b):
    """볼록 다각형 a를 b로 자른 넓이 (2D)"""
    out = [tuple(x) for x in a]; m = len(b); s = np.sign(sum(b[i][0]*b[(i+1) % m][1]-b[(i+1) % m][0]*b[i][1] for i in range(m))) or 1
    for i in range(m):
        p, q = b[i], b[(i+1) % m]; f = lambda c: s*((q[0]-p[0])*(c[1]-p[1])-(q[1]-p[1])*(c[0]-p[0])); r = []
        for j in range(len(out)):
            c, d = out[j], out[(j+1) % len(out)]; fc, fd = f(c), f(d)
            if fc >= 0: r.append(c)
            if fc*fd < 0: t = fc/(fc-fd); r.append((c[0]+(d[0]-c[0])*t, c[1]+(d[1]-c[1])*t))
        out = r
        if len(out) < 3: return 0, None
    A = .5*abs(sum(out[i][0]*out[(i+1) % len(out)][1]-out[(i+1) % len(out)][0]*out[i][1] for i in range(len(out)))); return A, np.mean(out, 0)
for nm in sys.argv[1:]:
    reset(); q = shots.ALL[nm]()
    if q.get("upd"): q["upd"](min(1., q["dur"]/2))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); cam = q["cam"](0) if q.get("cam") else None; G = {}
    for f in faces():
        n = f[3]; k = n if tuple(np.round(n, 2)+0.) > tuple(np.round(-n, 2)+0.) else -n; G.setdefault((*np.round(k, 2), round(float(k@f[2][0])/1.5e-4)), []).append(f)
    seen = {}
    for g in G.values():
        for i in range(len(g)):
            for j in range(i+1, len(g)):
                a, b = g[i], g[j]
                if a[0] == b[0] and set(a[0].data.polygons[a[1]].vertices) & set(b[0].data.polygons[b[1]].vertices): continue
                if a[3]@b[3] < 0: continue                              # 맞닿아 놓인 면은 보이지 않음
                if (a[2].min(0) > b[2].max(0)+1e-5).any() or (b[2].min(0) > a[2].max(0)+1e-5).any(): continue
                n = a[3]; u = np.cross(n, [0, 0, 1.] if abs(n[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u); A, c = clip(np.stack([a[2]@u, a[2]@w], 1), np.stack([b[2]@u, b[2]@w], 1))
                if A < 1.5e-4: continue
                P = u*c[0]+w*c[1]+n*(n@a[2][0]); vis = [not bpy.context.scene.ray_cast(dg, Vector(P+n*3e-4), Vector(n), distance=.012)[0]]
                if any(vis): seen.setdefault((a[0].name.split(".")[0], b[0].name.split(".")[0]), []).append((A*1e4, np.round(P, 3).tolist()))
    print("COP", nm, {k: (len(v), "%.0f cm2" % max(x[0] for x in v), max(v)[1]) for k, v in seen.items()})
