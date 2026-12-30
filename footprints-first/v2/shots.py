"""샷 렌더 실행기: python shots.py S03 [test] / 결과는 $SP/r/<샷>/"""
import sys, json, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import importlib, look
ALL = {}
for m in ("shots1", "shots2", "shots3", "shots4"):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m+".py")): M = importlib.import_module(m); ALL.update({k: v for k, v in vars(M).items() if k[0] == "S" and k[1:3].isdigit()})
R_ = lambda a, b: list(range(a, b))
MORE = {"S18": R_(45, 48)+R_(55, 60)+R_(186, 188)+R_(204, 209)+R_(264, 269)+R_(300, 302)+R_(318, 320), "S29": R_(13, 34)+R_(39, 40)+R_(43, 44)+R_(53, 56)+R_(65, 114)+R_(127, 150)+R_(153, 154)+R_(159, 160)+R_(167, 214), "S31": R_(11, 22), "S34": R_(17, 18)+R_(23, 26)+R_(29, 32)+R_(35, 36)+R_(47, 48)+R_(61, 64)+R_(73, 78)+R_(81, 82)+R_(85, 102)+R_(117, 120)+R_(129, 134)+R_(139, 140)+R_(143, 148)+R_(153, 156)+R_(161, 164)+R_(169, 170)+R_(175, 176)+R_(187, 192)}      # 손이나 빛이 빨리 지나가 중간 프레임을 지어낼 수 없는 구간: 모두 직접 그림
def more_(f, k):
    def g(*a): q = f(*a); q["more"] = list(q.get("more", []))+k; return q
    return g
ALL.update({n: more_(ALL[n], k) for n, k in MORE.items() if n in ALL})
def setcam(c): camera(c["loc"], c["to"], lens=c["lens"], roll=c.get("roll", 0), dof=c.get("dof"), fstop=c.get("fstop", 2.8))
def js(x):
    if isinstance(x, dict): return {k: js(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)): return [js(v) for v in x]
    return x if isinstance(x, (str, bool)) or x is None else float(x) if not isinstance(x, (int, np.integer)) else int(x)
def plan(q):
    N, k, mode = plan_(q); return N, sorted(set(k) | set(q.get("more", []))), mode      # more: 카메라 바로 앞을 무언가 지나는 구간에 더 넣는 키프레임
def plan_(q):
    N = int(round(q["dur"]*24)); mode = q.get("mode", "keys"); st = q.get("step", 24)
    if mode == "still": return N, [0], mode
    if "segs" in q:                        # 움직임이 있는 구간은 촘촘히, 가만히 있는 구간은 성기게 [(시작 초, 끝 초, 간격)]
        k = set([0, N-1]); [k.update(range(int(round(a*24)), min(N-1, int(round(b*24)))+1, st_)) for a, b, st_ in q["segs"]]; return N, sorted(k), "anim"
    if mode == "states": return N, [int(round(a*24)) for a in q["states"]], mode
    if mode == "loop": return N, list(range(q["period"])), "loop"
    if mode == "mixa":
        k = set([0, N-1]); [k.update(range(a, b+1, st)) for a, b in q["anim"]]; return N, sorted(k), "anim"
    if mode == "mix":                      # 움직이는 구간만 24fps로, 나머지는 키프레임
        k = set([0, N-1])
        for a, b in q["anim"]: k |= set(range(a, min(b, N-1)+1, q.get("astep", 1)))
        last = max(b for a, b in q["anim"]); k |= set(range(last, N, st)); return N, sorted(k), "keys"
    return N, sorted(set(list(range(0, N, st))+[N-1])), mode
def quality(n, q, k, mode):
    """본 렌더의 (폭, 표본 수). 잡음 제거와 빛 트리 덕분에 적은 표본으로 충분함 (t_q.py로 확인)"""
    if mode == "still": return 1920, 32
    if "q" in q: return q["q"]
    return (1280, 5 if n in ("S19", "S25", "S30", "S33") else 4) if k > 26 else (1600, 10) if k > 6 else (1600, 16)
def held(p):
    """다른 프로세스가 지금 그리고 있는 프레임인지. 죽은 프로세스의 잠금은 무시"""
    try: pid = int(open(p).read() or 0)
    except (OSError, ValueError): return False
    try: return pid > 0 and "shots.py" in open(f"/proc/{pid}/cmdline").read()
    except OSError: return False
def pr(x): return {k: (list(map(float, v)) if hasattr(v, "__len__") else float(v)) for k, v in x.items() if v is not None}
def meta(n, q):
    """합성기가 읽을 정보: 키프레임 번호, 매 프레임의 카메라와 공기 효과"""
    N, ks, mode = plan(q); d = f"{SP}/r/{n}"; os.makedirs(d, exist_ok=True); json.dump(dict(frames=N, mode="states" if mode == "still" else mode, keys=ks, cams=[pr(q["cam"](i/24)) for i in range(N)], fx=[js((q.get("fx") or (lambda t: {}))(i/24)) for i in range(N)], cuts=list(q.get("cuts", [])), rep=[[int(round(a*24)), int(round(b*24))] for a, b in q.get("rep", [])], flow=q.get("flow", True), ea=q.get("ea", 1.), z=True), open(f"{d}/meta.json", "w")); return d
if __name__ == "__main__":
    n = sys.argv[1]; test = "test" in sys.argv; reset(); q = ALL[n](); N, ks, mode = plan(q); cam = q["cam"]
    if test:
        import post, comp; os.makedirs(f"{SP}/rt", exist_ok=True); json.dump(dict(N=N, keys=len(ks), mode=mode, w=q.get("w", 1600), spp=q.get("spp", 48)), open(f"{SP}/rt/{n}.json", "w")); ts = [float(a) for a in sys.argv[3:]] or [q["dur"]*.05, q["dur"]*.5, q["dur"]*.95]
        for j, t in enumerate(ts):
            t0 = time.time()
            if mode == "states" and j: reset(); q = ALL[n](int(sum(a <= t for a in q["states"])-1)); cam = q["cam"]
            elif mode == "states" and t >= q["states"][1]: reset(); q = ALL[n](int(sum(a <= t for a in q["states"])-1)); cam = q["cam"]
            (q.get("upd") or (lambda t: 0))(t); setcam(cam(t)); f = f"{SP}/rt/{n}_{j}"; os.makedirs(f"{SP}/rt", exist_ok=True); render(f, 768, int(os.environ.get("SPP", "14")), passes=("z",)); im, z = look.read(f+".exr", True); import cv2; im = comp.effects(comp.up(im), z, pr(cam(t)), (q.get("fx") or (lambda t: {}))(t), t); cv2.imwrite(f+".png", cv2.resize(look.grade(im, **post.LOOK.get(n, post.LOOK["*"])), (960, 402), interpolation=cv2.INTER_AREA)[..., ::-1]); print(n, t, "s", round(time.time()-t0, 1))
        sys.exit()
    d = meta(n, q); T = time.time(); c = 0
    only = [int(a) for a in os.environ.get("ONLY", "").split(",") if a]; w, spp = quality(n, q, len(ks), mode); w = int(os.environ.get("RW", w)); spp = int(os.environ.get("SPP", spp))
    for i in (only or ks):
        f = f"{d}/{i:04d}"
        if os.path.exists(f+".exr") and not only: continue
        if held(f+".lock"): continue
        open(f+".lock", "w").write(str(os.getpid()))
        if mode == "states" and i: reset(); q = ALL[n](ks.index(i)); cam = q["cam"]
        (q.get("upd") or (lambda t: 0))(i/24); setcam(cam(i/24)); C = scene().cycles; C.adaptive_min_samples = min(8, spp); C.adaptive_threshold = .05; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; render(f+"_", w, spp, passes=("z",)); os.replace(f+"_.exr", f+".exr"); os.remove(f+".lock"); c += 1; print(n, i, "/", N, round((time.time()-T)/c, 1), "s/frame", flush=True)
