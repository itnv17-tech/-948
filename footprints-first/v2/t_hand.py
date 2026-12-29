import sys; sys.path.insert(0, ".")
from room import *
from act import *; import look
w = sys.argv[1]; S = reset(); world((.10, .10, .11)); z = .80; plane("g", (0, 0, z), 2, 2, mat("paper", (.62, .58, .48), .8)); light("AREA", (.9, -.1, z+.7), 9, (1, .80, .58), .2, (0, 0, z)); light("AREA", (-.8, -.5, z+.6), 2.5, (.6, .75, 1), .4, (0, 0, z))
if w == "pen": A = Actor("sweater", hide_head=True); A.place(0, 0, 0, 0).desk(reach=False); tip = V(-.05, -.42, z); L = .15; r = .0036
else: A = Actor("sweater", targets=mh.child(), hide_head=True); A.place(0, 0, .30, 0).desk(reach=False); tip = V(-.02, -.28, z); L = .075; r = .0052
D = A.pen("R", A.local(tip), gap=.010 if w == "pen" else .012, ext=.032 if w == "pen" else .022); A.done(); Dw = yawm(math.degrees(A.root.rotation_euler[2]))@D; print("err", A._penfit("R", .010 if w == "pen" else .012)[4], A._penfit("R", .010 if w == "pen" else .012)[0]); pencil(tip, tip+Dw*L) if w == "pen" else cyl("cr", tip, tip+Dw*L, r, mat("crb", (.012, .012, .013), .5), 16)
for i, (o, l) in enumerate((((.02, -.05, .42), 42), ((.34, -.12, .13), 42), ((-.28, -.26, .16), 42))): camera(tip+V(*o), tip+V(-.02, .02, .03), lens=l); f = f"{SP}/b/hn_{w}{i}"; render(f, 460, 20, h=400); look.show(f+".exr", f+".png", expo=1.)
