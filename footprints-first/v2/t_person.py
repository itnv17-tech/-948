import sys, time; sys.path.insert(0, ".")
from people import *; import look
S = reset(); kind = sys.argv[1]; P = Person(mh.woman(mh.FEAR), kind, scarf=(.42, .018, .014))
P.pose({"upperarm01.L": ((0, 1, 0), 38), "upperarm01.R": ((0, 1, 0), -38), "head": [((0, 0, 1), 14), ((1, 0, 0), -4)]}); P.look((10, 0)); P.update()
if kind == 'sweater': t0 = time.time(); P.drape(); print('drape', round(time.time()-t0, 1))
e = P.B.at("eye.L")*.5+P.B.at("eye.R")*.5
world((.006, .009, .018)); light("AREA", e+V(.9, -.6, .5), 14, (1, .62, .32), .35, e); light("AREA", e+V(-1.3, .5, .6), 9, (.35, .55, 1), .6, e); light("AREA", e+V(0, -1.6, -.6), 1.2, (.5, .6, .9), 1., e)
for nm, c, l in (("back", V(-1.1, 1.0, .1), 60), ("wide", V(.35, -2.3, .05), 40), ("close", V(.2, -.95, .02), 58)) if kind != "hood" else (("wide", V(1.5, 1.9, .1), 45), ("close", V(-.35, -.9, .02), 58)):
    camera(e+c, e+V(0, 0, -.33 if nm == "wide" else -.05), lens=l, dof=e, fstop=2.2); t = time.time(); f = f"{SP}/b/p_{kind}_{nm}"; render(f, 960, 40, h=640 if nm == "wide" else None); print("t", round(time.time()-t, 1)); look.show(f+".exr", f+".png", expo=1.7)
