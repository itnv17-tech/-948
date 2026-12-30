"""Cycles 내부 통계: 어느 단계에서 시간을 쓰는지"""
import sys, time; from shots import *; import _cycles; _cycles.enable_print_stats()
n, t = sys.argv[1], float(sys.argv[2]); reset(); scene().render.use_persistent_data = False; q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); S = scene(); C = S.cycles; C.adaptive_min_samples = 8; C.adaptive_threshold = .05; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; C.use_light_tree = False
render(f"{SP}/rt/pp_{n}", 640, 8, passes=("z",))
