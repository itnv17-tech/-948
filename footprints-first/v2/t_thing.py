import sys, time; sys.path.insert(0, ".")
from thing import *; import look
S = reset(); m = thing_mats(); c = cloth_mat(); which = sys.argv[1]; world((.004, .006, .012))
gr = mat("snow", (.8, .82, .86), .8); plane("g", (0, 0, 0), 6, 6, gr)
if which == "foot":
    l = leg(1, m, c); light("SPOT", (.5, 2.6, .75), 60, (1, .86, .68), .03, (0, 0, .15), spot_size=math.radians(26), spot_blend=.5); light("AREA", (-2, -2, 2.5), 6, (.4, .55, 1), 1., (0, 0, .5)); cam = [((.75, 1.25, .42), (0, 0, .12), 45), ((1.0, 2.6, .9), (0, 0, .75), 40)]
else:
    h = hand(1, m, res=.003); h.location = (0, 0, 1.5); cyl("arm", (0, 0, 1.55), (.03, .05, 2.2), .020, m, r2=.028); light("AREA", (.8, -.9, 1.7), 8, (1, .7, .42), .3, (0, 0, 1.35)); light("AREA", (-1, 1, 1.9), 9, (.4, .55, 1), .5, (0, 0, 1.3)); cam = [((.25, -.95, 1.36), (0, 0, 1.32), 55), ((.75, -.75, 1.4), (0, 0, 1.35), 50)]
for i, (a, b, l) in enumerate(cam): camera(a, b, lens=l, dof=b, fstop=4); t = time.time(); f = f"{SP}/b/th_{which}{i}"; render(f, 960, 40); print("t", round(time.time()-t, 1)); look.show(f+".exr", f+".png", expo=1.4)
