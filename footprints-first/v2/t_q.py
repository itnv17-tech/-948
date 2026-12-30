"""표본 수에 따른 화질: 기준(표본 40)과의 차이"""
import sys, time; from shots import *; import cv2, post, comp
n, t = sys.argv[1], float(sys.argv[2]); reset(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); C = scene().cycles; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; C.adaptive_threshold = .05; R = None
for tag, spp, tree in (("ref", 40, 1), ("tree8", 8, 1), ("no8", 8, 0), ("no6", 6, 0), ("no4", 4, 0)):
    C.adaptive_min_samples = min(spp, 8); C.use_light_tree = bool(tree); t0 = time.time(); f = f"{SP}/rt/q_{n}_{tag}"; render(f, 640, spp, passes=("z",)); dt = time.time()-t0; im = look.read(f+".exr", True)[0]; g = np.sqrt(np.clip(im*post.LOOK.get(n, post.LOOK["*"]).get("exp", 1.), 0, 1))*255; R = g if R is None else R; d = np.abs(g-R); print(n, tag, "time", round(dt, 1), "rmse", round(float(np.sqrt((d**2).mean())), 2), "p99", round(float(np.percentile(d, 99)), 1), flush=True)
