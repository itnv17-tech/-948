import sys; sys.path.insert(0, ".")
from shots3 import *; import look
reset(); world((.05, .07, .10)); T = Thing(.45, 1.); plane("g", (0, 0, 0), 20, 20, mat("g", (.5, .52, .56), .9)); ft, hp_, _ = __import__('thing').walk(.12); T.pose((0, 0, 0), 0, feet=ft, hip=hp_, lean=9, arms=((5, 3, 4), (4, 12, 14)), wind=(-.55, .25, .7)); light("AREA", (3, 3, 4), 160, (.6, .8, 1.), 1., (0, 0, 1.4)); light("AREA", (-3, -3, 3), 60, (1, .8, .6), 1., (0, 0, 1.4))
for i, (a, l) in enumerate((((.6, 5.2, 1.7), 40), ((3.6, 3.6, 1.7), 40), ((-1.2, -5, 1.7), 40))): camera(a, (0, 0, 1.55), lens=l); f = f"{SP}/b/dbg{i}"; render(f, 480, 16, h=560); look.show(f+".exr", f+".png", expo=1.3)
