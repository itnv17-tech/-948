import sys; sys.path.insert(0, ".")
from shots1 import *; import look
reset(); world((.10, .13, .19)); plane("g", (0, 0, 0), 9, 9, mat("snow", (.7, .73, .78), .8)); light("AREA", (-2.6, 2.2, 2.4), 110, (1, .90, .8), .8, (0, 0, 1.1)); light("AREA", (2.2, 1.5, 2.2), 25, (.5, .7, 1), 1., (0, 0, 1.1)); t0 = __import__("time").time(); A = Actor("hood", hide_head=True); A.place(0, 0, 0, 0).walk(.12).done(); print("build", __import__("time").time()-t0)
for i, (a, b, l) in enumerate((((.5, 2.5, 1.55), (0, 0, 1.15), 50), ((-1.9, 1.6, 1.4), (0, 0, 1.15), 50))): camera(a, b, lens=l); f = f"{SP}/b/bk{i}"; render(f, 560, 20, h=700); look.show(f+".exr", f+".png", expo=1.1)
