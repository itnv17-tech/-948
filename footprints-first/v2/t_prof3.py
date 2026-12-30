"""무엇이 느린지: 반사 횟수, 심도, 머리카락, 조명, 적응 표본, 노이즈 제거를 하나씩 끄고 잰다"""
import sys, time; from shots import *
n, t = sys.argv[1], float(sys.argv[2]); reset(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); S = scene(); C = S.cycles; C.adaptive_min_samples = 8; C.adaptive_threshold = .05; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; C.use_light_tree = False
def go(tag): t0 = time.time(); render(f"{SP}/rt/pp_{n}", 640, 8, passes=("z",)); print(n, tag, round(time.time()-t0, 1), flush=True)
go("first"); go("base"); C.use_denoising = False; go("nodenoise"); C.use_denoising = True
b = C.max_bounces; C.max_bounces = 0; go("bounce0"); C.max_bounces = b
C.use_adaptive_sampling = False; go("noadapt"); C.use_adaptive_sampling = True
c = S.camera.data; d = c.dof.use_dof; c.dof.use_dof = False; go("nodof"); c.dof.use_dof = d
tr = C.transparent_max_bounces; C.transparent_max_bounces = 2; go("transp2"); C.transparent_max_bounces = tr
print(n, [(o.name, len(o.data.polygons)) for o in sorted((o for o in S.objects if o.type == "MESH"), key=lambda o: -len(o.data.polygons))[:7]], [(o.name, o.data.type) for o in S.objects if o.type == "LIGHT"], [o.name for o in S.objects if o.type not in ("MESH", "LIGHT", "CAMERA", "EMPTY")][:9])
