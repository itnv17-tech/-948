"""자세와 동작"""
from people import *
FOOTZ = .8164
def yawm(a): return mh.rot((0, 0, 1), a)
class Actor:
    def __init__(s, outfit="hood", expr=None, targets=None, scarf=(.42, .018, .014), **k):
        s.P = Person(targets or mh.woman(expr or {}), outfit, scarf=scarf, **k); s.B = s.P.B; f = s.B.v[s.B.F[s.B.G == "body"].ravel()]; s.fz = -f[:, 2].min()-.003; s.root = s.P.root
    def place(s, x, y, z=0., yaw=0.): s.root.location = (x, y, z+s.fz); s.root.rotation_euler = (0, 0, math.radians(yaw)); return s
    def base(s, arms=40, head=(0, 0, 0), spine=0, breath=0., move=(0, 0, 0), extra=None, look=(0, 0), twist=0, fing=22):
        """yaw 0이면 -Y를 봄. head = (yaw, pitch(+숙임), roll)"""
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); d = {"upperarm01.L": [(Y, arms), (X, -4)], "upperarm01.R": [(Y, -arms), (X, -4)], "spine03": [(X, spine*.5+breath*.7), (Z, twist*.5)], "spine02": [(X, spine*.5-breath*.4), (Z, twist*.5)], "neck01": [(X, head[1]*.35), (Z, head[0]*.35), (Y, head[2]*.4)], "head": [(Y, head[2]*.6), (X, head[1]*.65), (Z, head[0]*.65)], "shoulder01.L": (Y, -breath*1.2), "shoulder01.R": (Y, breath*1.2)}
        for q in "2345":
            for j in "123":
                for sd in "LR": d[f"finger{q}-{j}.{sd}"] = (Y, fing*(1 if sd == "L" else -1))
        d.update(extra or {}); s.P.pose(d, move); s.P.look(look); return s
    def feet(s, L, R, pole=(0, -1, .1)):
        """발목 목표(몸 좌표; 서 있을 때 발목 기준 이동량)와 발 피치"""
        for sd, g in (("L", L), ("R", R)):
            if g is None: continue
            r = s.B.head[s.B.ix["foot."+sd]]; s.B.limb("upperleg01."+sd, "lowerleg01."+sd, "foot."+sd, r+V(*g[:3]), pole); s.B.orient("foot."+sd, mh.rot((1, 0, 0), g[3] if len(g) > 3 else 0))
        return s
    def reach(s, sd, goal, pole=(0, .6, -1), hand=None):
        """손목을 몸 좌표 goal로"""
        s.B.limb("upperarm01."+sd, "lowerarm01."+sd, "wrist."+sd, goal, pole)
        if hand is not None: s.B.orient("wrist."+sd, hand)
        return s
    def done(s): s.P.update(); return s
    def world(s, p): return np.array(s.root.matrix_basis@Vector(p)) if False else yawm(math.degrees(s.root.rotation_euler[2]))@np.asarray(p, float)+np.array(s.root.location)
    def local(s, p): return yawm(-math.degrees(s.root.rotation_euler[2]))@(np.asarray(p, float)-np.array(s.root.location))
    def walk(s, ph, stride=.62, arms=38, **k):
        """앞(-Y)으로 걷기. ph: 걸음 주기(2보)"""
        f = []
        for o in (0., .5):
            p = (ph+o) % 1
            if p < .6: y = lerp(-stride*.5*1.2, stride*.5*1.2, p/.6); z = 0; a = 0 if p < .42 else (p-.42)/.18*22
            else: q = (p-.6)/.4; e = q*q*(3-2*q); y = lerp(stride*.5*1.2, -stride*.5*1.2, e); z = .10*math.sin(math.pi*q)**.8; a = 22*(1-q)**2-10*math.sin(math.pi*q)*q
            f.append((0, y, z, a))
        sw = math.sin(ph*2*math.pi); X = (1, 0, 0); s.base(arms, move=(.012*math.sin(ph*2*math.pi+.5), 0, -.022+.014*math.cos(ph*4*math.pi)), extra={"upperarm01.L": [((0, 1, 0), arms), (X, 13*sw)], "upperarm01.R": [((0, 1, 0), -arms), (X, -13*sw)], **k.pop("extra", {})}, **k); return s.feet(*f)
    def desk(s, h=.45, breath=0., head=(0, 12, 0), look=(0, 0), spine=10, hands=((.16, -.40, .80), (-.16, -.38, .80)), reach=True, hrot=(None, None), **k):
        """의자에 앉아 책상에 팔을 올림 (몸 좌표, -Y가 앞)"""
        dz = -(s.B.head[s.B.ix["upperleg01.L"]][2]+s.fz)+h+.085; s.base(30, head, spine, breath, (0, 0, dz), look=look, **k); s.feet((-.03, -.36, 0, 0), (.03, -.42, 0, 0), (0, -1, .6))
        if reach:
            for sd, g, m, p in (("L", hands[0], mh.rot((0, 0, 1), -28)@mh.rot((0, 1, 0), 46), (1, .8, -.7)), ("R", hands[1], mh.rot((0, 0, 1), 28)@mh.rot((0, 1, 0), -46), (-1, .8, -.7))): s.reach(sd, V(*g)-V(0, 0, s.fz), p, hrot[0 if sd == "L" else 1] if hrot[0 if sd == "L" else 1] is not None else m)
        return s
    def sit(s, breath=0., head=(0, 6, 0), look=(0, 0), knees=.40, hug=True, spine=16):
        """바닥에 앉아 무릎을 끌어안음. 등은 +Y쪽 벽"""
        dz = -(s.B.head[s.B.ix["upperleg01.L"]][2]+s.fz)+.115; s.base(30, head, spine, breath, (0, 0, dz), look=look); a = s.B.head[s.B.ix["foot.L"]]; az = 0
        s.feet((-.02, -.47, 0, 0), (.02, -.44, 0, 0), (0, -.35, 1))
        if hug: k = (s.B.at("lowerleg01.L")+s.B.at("lowerleg01.R"))/2; s.reach("L", k+V(.03, -.115, -.10), (1, .2, -.3), mh.rot((0, 0, 1), -62)@mh.rot((0, 1, 0), 25)); s.reach("R", k+V(-.05, -.100, -.135), (-1, .2, -.3), mh.rot((0, 0, 1), 58)@mh.rot((0, 1, 0), -25))
        return s
