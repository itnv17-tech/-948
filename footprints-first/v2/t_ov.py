"""프레임마다 드는 고정 비용: 움직인 뒤 표본 수를 바꿔 가며 잼"""
import sys, time; from shots import *
n, t = sys.argv[1], float(sys.argv[2]); reset(); q = ALL[n](); C = scene().cycles; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; C.adaptive_min_samples = 1; k = 0
def go(tag, w=160, spp=1, dn=True): global k; k += 1; (q.get("upd") or (lambda t: 0))(t+k*.083); C.use_denoising = dn; t1 = time.time(); setcam(q["cam"](t+k*.083)); render(f"{SP}/rt/ov_{n}", w, spp, passes=("z",)); print("\n@", n, tag, round(time.time()-t1, 1), flush=True)
go("first"); go("160px"); go("1280 1spp nodn", 1280, 1, False); go("1280 1spp", 1280, 1); go("1280 4spp", 1280, 4); print()
