import sys, time; sys.path.insert(0, ".")
from kit import *; import mh, look
S = reset(); B = mh.Body(mh.woman(mh.FEAR if "fear" in sys.argv else {}))
print("height", B.v[B.F[B.G == "body"].ravel()][:, 2].min(), B.v[B.F[B.G == "body"].ravel()][:, 2].max())
v, f, uv, fuv, W, u = B.part(); 
D = mh.MHD
def skinb(n, b):
    t = n.img(D+"/skins/textures/young_lightskinned_female_diffuse3.png", n.uv()); c = n.mix(.35, t.outputs[0], (.86, .62, .50), "MULTIPLY"); n.set(b, "Base Color", c)
    g = n.noise(900, 3, .6, co=n.obj()); n.set(b, "Normal", n.bump(n.math("ADD", n.math("MULTIPLY", t.outputs[0], 1.6), n.math("MULTIPLY", g, .25)), .22, .002)); n.set(b, "Roughness", n.math("ADD", .42, n.math("MULTIPLY", g, .12)))
sk = mat("skin", rough=.48, sss=.35, sssr=(1, .35, .18), ssss=.012, build=skinb)
mesh("body", v, f, sk, uv=uv, fuv=fuv, sub=1)
def tex(name, path, rough=.5, cut=True, dark=1., sheen=0, spec=.5):
    def b(n, p):
        t = n.img(path, n.uv()); n.set(p, "Base Color", n.mix(1., t.outputs[0], (dark,)*3, "MULTIPLY"))
        if cut: n.set(p, "Alpha", t.outputs[1])
    return mat(name, rough=rough, build=b, sheen=sheen, spec=spec)
for fo, nm, m, sb in (("eyes/high-poly", "high-poly", tex("eye", D+"/eyes/materials/brown_eye.png", .05, True), 1), ("eyebrows/eyebrow010", "eyebrow010", None, 0), ("eyelashes/eyelashes02", "eyelashes02", None, 0), ("hair/bob02", "bob02", None, 0), ("teeth/teeth_base", "teeth_base", mat("teeth",(.6,.55,.48),.25), 0)):
    a = B.fit(fo, nm)
    if m is None:
        import glob; p = [q for q in glob.glob(f"{D}/{fo}/*.png") if "diffuse" in q or "Diffuse" in q or True][0]; print(nm, p); m = tex(nm, p, .45, True, .35 if "hair" in fo else .6)
    mesh(nm, a[0], a[1], m, uv=a[2], fuv=a[3], sub=sb)
h = B.at("head"); e = B.at("eye.L")*.5+B.at("eye.R")*.5; print("eye", e)
world((.006, .009, .018)); light("AREA", e+V(.9, -.5, .35), 9, (1, .62, .32), .35, e); light("AREA", e+V(-1.2, .3, .6), 5, (.35, .55, 1), .6, e); light("AREA", e+V(0, -1.2, -.9), .7, (.5, .6, .9), 1., e)
camera(e+V(.16, -.95, .02), e+V(0, 0, -.035), lens=62, dof=e, fstop=2.)
t = time.time(); render("/tmp/claude-0/s/714883498024/scratchpad/b/face", 1100, 48); print("t", time.time()-t); look.show("/tmp/claude-0/s/714883498024/scratchpad/b/face.exr", "/tmp/claude-0/s/714883498024/scratchpad/b/face.png", expo=1.6)
