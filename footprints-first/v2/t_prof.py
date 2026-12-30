"""렌더 비용 분석: python t_prof.py S23 6.3 '1280,16,8,.05,FAST' ... (폭, 표본, 최소표본, 문턱, 전처리)"""
import sys, time; from shots import *; import cv2, post, comp
n, t = sys.argv[1], float(sys.argv[2]); reset(); t0 = time.time(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); print(n, "build", round(time.time()-t0, 1)); C = scene().cycles; out = []
for a in sys.argv[3:]:
    w, spp, mn, th, pf, *ex = a.split(","); bo = int(ex[0]) if ex else 5; C.max_bounces = bo; C.diffuse_bounces = min(3, bo-1); C.glossy_bounces = min(3, bo-1); C.transmission_bounces = min(4, bo); C.use_light_tree = not (len(ex) > 1 and ex[1] == "0"); C.adaptive_min_samples = int(mn); C.adaptive_threshold = float(th); C.denoising_prefilter = pf; C.denoising_quality = "HIGH" if pf == "ACCURATE" else "BALANCED"; t0 = time.time(); (q.get("upd") or (lambda t: 0))(t); f = f"{SP}/rt/prof_{n}_{len(out)}"; render(f, int(w), int(spp), passes=("z",)); dt = time.time()-t0; im, z = look.read(f+".exr", True); im = comp.up(im); g = look.grade(im, **post.LOOK.get(n, post.LOOK["*"])); cv2.imwrite(f+".png", g[..., ::-1]); out.append(im); print(n, a, "time", round(dt, 1), flush=True)
R = out[-1]
for a, im in zip(sys.argv[3:], out): d = np.abs(np.sqrt(np.maximum(im, 0))-np.sqrt(np.maximum(R, 0)))*255; print(n, a, "rmse(sqrt,255)", round(float(np.sqrt((d**2).mean())), 2), "p99", round(float(np.percentile(d, 99)), 2))
