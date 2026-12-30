import sys, time; sys.path.insert(0, ".")
from world import *; import look
S = reset(); which = sys.argv[1]; t0 = time.time(); sm_ = snow_mat(which == "print")
if which == "night": Field(range(1, 37)).build(sm_); surround(700); world((.0035, .006, .014)); cabin_out(0, snow=sm_); lamp_pole(); fm = flag_mats(); [flag(i, fm) for i in range(1, 41)]; cams = [((-7.5, 15.5, 1.7), (.6, 2., 1.3), 30, None), ((1.62, .35, 1.42), (1.25, 20, .9), 32, None)]
elif which == "day": Field(range(1, 41)).build(sm_); surround(700); world((.16, .19, .235), 1.); light("SUN", (0, 0, 9), 1.1, (1, .90, .80), math.radians(9), None).rotation_euler = (math.radians(20), math.radians(74), 0); cabin_out(70, snow=sm_); fm = flag_mats(); lamp_pole(on=False); screen_box((-4.2, 6)); cams = [((.35, -.4, 1.62), (0, 14, .55), 28, None), ((2.6, 11, 1.9), (0, 1.5, .8), 30, None)]
else: Field(range(1, 5)).build(snow_mat(True), fine=[(-.7, .7, .3, 1.7, .004)], ys=(0, 12), far=False); world((.10, .12, .15)); light("AREA", (-2.5, 3.5, 1.2), 90, (.8, .9, 1), 1.2, (0, .9, 0)); cams = [((.0, -.15, 1.25), (0, 1.15, 0), 32, None), ((.55, 1.75, .22), (.05, .9, .02), 35, None)]
print("build", round(time.time()-t0, 1))
for i, (a, b, l, d) in enumerate(cams): camera(a, b, lens=l, dof=d); t = time.time(); f = f"{SP}/b/ex_{which}{i}"; render(f, 960, 24); print("t", round(time.time()-t, 1)); look.show(f+".exr", f+".png", expo={"night": 3., "day": 1.7}.get(which, 1.3))
