import sys, time; sys.path.insert(0, ".")
from room import *; import look
S = reset(); w = sys.argv[1]; t0 = time.time(); room(pages=("log_l", "log_sum"), time_=(23, 38, 12)); world((.003, .005, .012)); lamp_pole(); sn = snow_mat(); print("build", round(time.time()-t0, 1))
z = DESK[4]
if w == "a": Field(range(1, 37)).build(sn); surround(700, needles=1.) if 0 else surround(700); fm = flag_mats(); [flag(i, fm) for i in range(1, 41)]; cams = [((1.70, -1.25, 1.42), (1.42, 6, .98), 30, None), ((2.2, -3.4, 1.25), (-.1, -.2, 1.35), 24, None)]
elif w == "b": cams = [((.35, -.35, 1.15), (.45, -3.9, .95), 24, None), ((-1.7, -2.6, 1.6), (1.8, -.4, 1.0), 26, None)]
else: cams = [((1.60, -1.02, z+.46), (1.66, -.52, z), 38, (1.66, -.50, z)), ((2.02, -.95, z+.32), (2.30, -.40, z+.08), 45, (2.3, -.42, z+.08)), ((1.05, -.98, z+.22), (1.12, -.40, z+.12), 45, (1.12, -.5, z+.12))]
for i, (a, b, l, d) in enumerate(cams): camera(a, b, lens=l, dof=d, fstop=4); t = time.time(); f = f"{SP}/b/rm_{w}{i}"; render(f, 960, 32); print("t", round(time.time()-t, 1)); look.show(f+".exr", f+".png", expo=2.2)
