import sys; sys.path.insert(0, ".")
from act import *; import look
reset(); world((.10, .13, .19)); light("AREA", (-2.6, 2.2, 2.4), 110, (1, .90, .8), .8, (0, 0, 1.5)); light("AREA", (2.2, -1.5, 2.2), 45, (.5, .7, 1), 1., (0, 0, 1.5)); A = Actor("sweater"); A.place(0, 0, 0, 0).base().done()
for i, (a, b, l) in enumerate((((-1.3, .1, 1.6), (0, 0, 1.5), 60), ((.5, 1.3, 1.6), (0, 0, 1.5), 60), ((.7, -1.1, 1.6), (0, 0, 1.5), 60))): camera(a, b, lens=l); f = f"{SP}/b/hr{i}"; render(f, 480, 20, h=440); look.show(f+".exr", f+".png", expo=1.1)
