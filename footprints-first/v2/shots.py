"""샷 렌더 실행기: python shots.py S03 [test] / 결과는 $SP/r/<샷>/"""
import sys, json, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import importlib, look
ALL = {}
for m in ("shots1", "shots2", "shots3"):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m+".py")): M = importlib.import_module(m); ALL.update({k: v for k, v in vars(M).items() if k[0] == "S" and k[1:3].isdigit()})
def setcam(c): camera(c["loc"], c["to"], lens=c["lens"], roll=c.get("roll", 0), dof=c.get("dof"), fstop=c.get("fstop", 2.8))
def plan(q):
    N = int(round(q["dur"]*24)); mode = q.get("mode", "keys"); st = q.get("step", 24)
    if mode == "loop": return N, list(range(q["period"])), "loop"
    if mode == "mixa":
        k = set([0, N-1]); [k.update(range(a, b+1, st)) for a, b in q["anim"]]; return N, sorted(k), "anim"
    if mode == "mix":                      # 움직이는 구간만 24fps로, 나머지는 키프레임
        k = set([0, N-1])
        for a, b in q["anim"]: k |= set(range(a, min(b, N-1)+1, q.get("astep", 1)))
        last = max(b for a, b in q["anim"]); k |= set(range(last, N, st)); return N, sorted(k), "keys"
    return N, sorted(set(list(range(0, N, st))+[N-1])), mode
if __name__ == "__main__":
    n = sys.argv[1]; test = "test" in sys.argv; reset(); q = ALL[n](); N, ks, mode = plan(q); cam = q["cam"]; pr = lambda x: {k: (list(map(float, v)) if hasattr(v, "__len__") else float(v)) for k, v in x.items() if v is not None}
    if test:
        import post; ts = [float(a) for a in sys.argv[3:]] or [q["dur"]*.05, q["dur"]*.5, q["dur"]*.95]
        for j, t in enumerate(ts): t0 = time.time(); (q.get("upd") or (lambda t: 0))(t); setcam(cam(t)); f = f"{SP}/rt/{n}_{j}"; os.makedirs(f"{SP}/rt", exist_ok=True); render(f, 768, int(os.environ.get("SPP", "14")), passes=("z",)); im, z = look.read(f+".exr", True); im = post.apply(n, cv(im), cvz(z), pr(cam(t)), t) if 0 else im; import cv2; cv2.imwrite(f+".png", look.grade(im, **post.LOOK.get(n, post.LOOK["*"]))[..., ::-1]); print(n, t, "s", round(time.time()-t0, 1))
        sys.exit()
    d = f"{SP}/r/{n}"; os.makedirs(d, exist_ok=True); json.dump(dict(frames=N, mode=mode, keys=ks, cams=[pr(cam(i/24)) for i in range(N)], cuts=list(q.get("cuts", [])), flow=q.get("flow", True), ea=q.get("ea", 1.), z=True), open(f"{d}/meta.json", "w")); T = time.time(); c = 0
    only = [int(a) for a in os.environ.get("ONLY", "").split(",") if a]
    for i in (only or ks):
        f = f"{d}/{i:04d}"
        if os.path.exists(f+".exr") and not only: continue
        if os.path.exists(f+".lock"): continue
        open(f+".lock", "w").close(); (q.get("upd") or (lambda t: 0))(i/24); setcam(cam(i/24)); render(f+"_", q.get("w", 1600), q.get("spp", 48), passes=("z",)); os.replace(f+"_.exr", f+".exr"); os.remove(f+".lock"); c += 1; print(n, i, "/", N, round((time.time()-T)/c, 1), "s/frame", flush=True)
