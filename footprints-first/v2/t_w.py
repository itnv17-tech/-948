"""나뭇결 그림이 셰이더와 같은 결과를 내는지: SLOWWOOD=1과 비교"""
import sys, time; from shots import *; import cv2, post, comp
n, t, tag = sys.argv[1], float(sys.argv[2]), sys.argv[3]; reset(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); C = scene().cycles; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; C.adaptive_threshold = .05; C.adaptive_min_samples = 6; f = f"{SP}/rt/w_{n}_{tag}"
for k in range(2): t0 = time.time(); render(f, 1280 if k else 320, 6, passes=("z",)); print(n, tag, round(time.time()-t0, 1), flush=True)
im = look.read(f+".exr", True)[0]; cv2.imwrite(f+".png", look.grade(comp.up(im), **post.LOOK.get(n, post.LOOK["*"]))[..., ::-1])
