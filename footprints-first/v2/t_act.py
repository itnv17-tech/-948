import sys, time; sys.path.insert(0, ".")
from act import *; import look
S = reset(); w = sys.argv[1]; world((.05, .06, .08)); plane("g", (0, 0, 0), 9, 9, mat("snow", (.6, .62, .66), .8)); light("AREA", (2.2, -2.5, 2.6), 90, (1, .85, .7), 1., (0, 0, .8)); light("AREA", (-2.5, 1.5, 2.6), 60, (.6, .75, 1), 1., (0, 0, .8))
if w == "walk": A = Actor("hood"); A.place(0, 0, 0, 0).walk(.12).done(); cam = [((2.6, -.4, 1.1), (0, 0, .85), 40), ((.6, 3.0, 1.4), (0, 0, .85), 40)]
else: A = Actor("sweater", mh.FEAR); A.place(0, 0, 0, 0).sit().done(); A.P.drape(); cam = [((1.5, -2.2, .9), (0, -.1, .45), 40), ((-.5, -2.4, .5), (0, -.1, .45), 45)]
for i, (a, b, l) in enumerate(cam): camera(a, b, lens=l); f = f"{SP}/b/ac_{w}{i}"; render(f, 760, 24, h=620); look.show(f+".exr", f+".png", expo=1.)
