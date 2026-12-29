import sys, time; sys.path.insert(0, ".")
from thing import *; import look
S = reset(); w = sys.argv[1]; T = Thing(frost=.5, lamp=1. if w != "back" else 0.); world((.004, .006, .012)); plane("g", (0, 0, 0), 9, 9, mat("snow", (.8, .82, .86), .8))
if w == "back": T.pose(feet=((.15, .85, 0, 0), (-.15, -.85, 0, 0)), hip=1.40, lean=6); light("SPOT", (3, -3.5, 3.6), 420, (.8, .94, 1), .05, (0, 0, 1.4), spot_size=1.6); light("AREA", (-2.5, 2.8, 2.5), 25, (.5, .65, 1), 1., (0, 0, 1.5)); cam = [((.7, -5.0, 1.5), (0, 0, 1.62), 30, None)]
else: T.pose(head=(8, 14, 0), lean=5); light("AREA", (-2.5, -2.8, 3), 30, (.45, .6, 1), 1., (0, 0, 1.5)); cam = [((.9, 4.6, 1.5), (0, 0, 1.62), 30, None), ((.35, 1.7, 2.35), (0, .05, 2.45), 45, None)]
for i, (a, b, l, d) in enumerate(cam): camera(a, b, lens=l); t = time.time(); f = f"{SP}/b/tf_{w}{i}"; render(f, 800, 40, h=720); print("t", round(time.time()-t, 1)); look.show(f+".exr", f+".png", expo=1.5)
