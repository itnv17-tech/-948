"""2막: 규칙을 알아낸다. 그리고 확인하러 나간다."""
from shots1 import *
import textures
from thing import Thing, foot as tfoot
def night(k=1., lamp=True, amb=1., moon=0.):
    world((.0035*amb, .006*amb, .014*amb))
    if moon: o = light("SUN", (0, 0, 9), moon, (.55, .70, 1.), math.radians(4)); o.rotation_euler = Vector((.62, -.35, -.58)).to_track_quat("-Z", "Y").to_euler()
    return lamp_pole(power=420*k) if lamp else None
def left(h, m): return int(36-((h-21)*60+m)//5)                                  # 남은 발자국 수
def stand(n, frost=.5, lamp=0., z=-.108, **k):
    """남은 발자국 n개일 때: 두 발이 n, n+... 이 아니라 마지막 두 자국(n-1, n) 위에 서 있음. 등은 오두막 쪽"""
    T = Thing(frost, lamp); a, b = print_pos(n-1), print_pos(n); ym = (a[1]+b[1])/2; R, L = (a, b) if a[0] > 0 else (b, a); T.pose((0, ym, 0), feet=((R[0], R[1]-ym, z, 0), (L[0], L[1]-ym, z, 0)), hip=1.31, lean=k.pop("lean", 5), arms=k.pop("arms", ((3, 2, 5), (3, 4, 4))), **k); return T
def field(n, fine=(), boots=True, wave=(), trees=700, pair=True, refl=.35, hole=0., depth=.115, **k):
    sn = snow_mat(k.pop("close", False), hole=hole); Field(range(1, n+1), pair=pair, depth=depth, boots=her_boots() if boots else ()).build(sn, fine=fine, **k); trees and surround(trees); fm = flag_mats(); return [flag(i, fm, refl=refl) for i in range(1, 41)]
def woman_desk(expr=None, **k): A = Actor("sweater", expr); A.place(1.60, -1.06, FLOOR, 180).desk(**k).done(); return A
def S10():
    """비상 채널의 목소리"""
    room(time_=(20, 41, 0), hang=9, pages=("log_l", "log_blank")); night(); D = 7.0; z = DESK[4]; light("AREA", (.72, -1.1, z+.62), .55, (1, .62, .32), .25, (1.1, -.4, z+.1))
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.86, -1.12, z+.30), (.93, -.93, z+.245), t, D), to=PUSH((1.13, -.42, z+.12), (1.135, -.42, z+.125), t, D), lens=44, dof=(1.13, -.52, z+.13), fstop=2.8), step=34, spp=64)
def S11():
    """돌아가는 릴 (1.25초 주기 반복)"""
    room(time_=(20, 44, 0), hang=9, rec=(0, .5, True)); night(); z = DESK[4]; P = 30; r0 = .030+.050*math.sqrt(.5); st = dict(g=None); light("AREA", (2.55, -.75, z+.55), 1.0, (1, .66, .36), .22, (2.3, -.35, z+.08))
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] == "rec": [bpy.data.objects.remove(c, do_unlink=True) for c in list(o.children_recursive)]; bpy.data.objects.remove(o, do_unlink=True); break
    def upd(t):
        if st["g"]: [bpy.data.objects.remove(c, do_unlink=True) for c in list(st["g"].children_recursive)]; bpy.data.objects.remove(st["g"], do_unlink=True)
        k = (t*24 % P)/P; w = 2*math.pi*k; st["g"] = recorder((2.30, -.40, z+.001), -.10, k*2*math.pi/3*(r0/.055), .5, True, vu=-14+13*math.sin(w*2)+7*math.sin(w*5+1)+4*math.sin(w*9))
    return dict(dur=6.4, mode="loop", period=P, upd=upd, cam=lambda t: dict(loc=(1.98, -.80, z+.40), to=(2.285, -.385, z+.075), lens=42, dof=(2.25, -.40, z+.09), fstop=2.8), spp=40, w=1440)
def master(h, m, n, tree=None, alone=False, pages=("log_l", "log_r"), head=(0, 4, 0), moon=.022, **k):
    """창문 너머의 깃발 줄. 같은 구도로 여러 번 돌아온다"""
    room(time_=(h, m, 0), hang=5, pages=pages, rec=(0, .5, False)); night(moon=moon, amb=1.6); field(n); tree_like(*(tree or (.02, print_pos(n)[1]-.85)), fat=1.7); return None if alone else woman_desk(head=head, **k)
MC = dict(loc=(2.06, -1.98, 1.50), to=(.47, 8, 1.02), lens=31, dof=12., fstop=4.)
MC2 = (2.03, -1.80, 1.49); NHZ = ((.0060, .0100, .0210), 26, 30, .82)
def S12():
    """아홉 시"""
    master(21, 0, 36, (-1.80, 61.6)); D = 4.6; return dict(dur=D, cam=lambda t: dict(MC, loc=PUSH(MC["loc"], MC2, t, D)), step=14, spp=64, fx=lambda t: dict(haze=NHZ))
def beamset(y, x=.35, r=1.35, power=5200.):
    """관측소 탐조등: 오두막 쪽에서 낮게 비춤"""
    p = V(x+11., y-10, 6.4); return light("SPOT", p, power, (1, .97, .90), .05, (x, y, 0), spot_size=2*math.atan(r/np.linalg.norm(p-V(x, y, 0))), spot_blend=.22)
def tree_like(x, y, seed=4, fat=1.):
    """빛 가장자리에 선, 죽은 나무처럼 보이는 것. 늘어진 잔가지가 손가락처럼 다섯. fat: 멀리서도 읽히게 굵기 배율"""
    r = np.random.default_rng(seed); bk = tree_mats(.45)[0]; z = np.linspace(-.15, 3.5, 40); P = lambda q: V(x+.05*math.sin(q*1.3+.4)+.03*math.sin(q*3.1), y+.04*math.sin(q*1.1), q); it = [(np.array([P(q) for q in z]), .068+.075*np.exp(-np.clip(z, 0, 9)*5)-.008*z+.008*np.sin(z*9)*np.sin(z*3.7))]
    for zz, a, L, dr in ((2.35, .3, .75, .25), (1.62, 2.9, .62, .55), (1.95, 1.9, .5, .1)): s = np.linspace(0, 1, 10); it.append((np.array([P(zz)+V(math.cos(a)*q*L, math.sin(a)*q*L, .10*q-dr*2.2*q*q*L) for q in s]), .020*(1-s*.75)))
    e = it[2][0][-1]; s = np.linspace(0, 1, 7)
    for k in range(5): it.append((np.array([e+V((k-2)*.022*q**.7+.01*math.sin(k*2+q*3), .01*k, -(.30+.05*math.sin(k*1.7))*q) for q in s]), .0062*(1-s*.7)))
    for k in range(9): a = r.uniform(0, 6.28); zz = r.uniform(.8, 3.2); L = r.uniform(.05, .22); it.append((np.array([P(zz), P(zz)+V(math.cos(a)*L, math.sin(a)*L, r.uniform(-.1, .05))]), np.array([.012, .004])))
    return tubes("deadtree", [(p, r_*fat) for p, r_ in it], bk, 14)
def S12b():
    """쌍안경: 맨 끝 깃발 넷 옆에는 아무것도 없다. 빛 가장자리에 가느다란 나무"""
    night(lamp=False, amb=1.3); field(36, fine=[(-.8, 2.7, 57, 72, .012)], refl=0, hole=1.); tree_like(-1.80, 61.6); L = beamset(66.4, r=2.0, power=9000.); D = 8.6; Y = lambda t: 66.4-(66.4-61.9)*sm(3.6, 6.8, t)
    def upd(t): y = Y(t); L.location = (.35+11., y-10, 6.4)
    return dict(dur=D, segs=[(0, 0, 1), (3.55, 6.85, 1)], q=(1440, 6), mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=(4.4, Y(t)-16.2, 5.6), to=(.05, Y(t)+.1, .34), lens=100), spp=24, w=1440)
def S13(gone=False):
    """36번째 깃발. 발자국, 그리고 그 옆의 나무"""
    night(lamp=False, amb=1.3); fl = field(35 if gone else 36, fine=[(-.9, 2.7, 57.5, 66, .009)], refl=0, hole=1.); gone or tree_like(-1.80, 61.6); beamset(61.9); f36 = fl[35]; C = dict(loc=(3.7, 46.6, 5.9), to=(-.22, 62.05, .40), lens=142); r0 = tuple(f36.rotation_euler)
    if not gone: return dict(dur=3.4, cam=lambda t: C, step=200, spp=96)
    def upd(t): a = math.exp(-t*.95); f36.rotation_euler = (r0[0]+.085*a*math.sin(t*8.2), r0[1]+.15*a*math.sin(t*8.2+.5), r0[2]+.25*a*math.sin(t*5.1))
    return dict(dur=9.4, mode="mixa", anim=[(0, 96)], step=2, upd=upd, cam=lambda t: C, spp=48, w=1600)
def S13c(): return S13(True)
def S13b():
    """고개를 숙여 시각을 적는다"""
    room(time_=(21, 5, 0), hang=8, pages=("log_l", "log_r1")); night(); z = DESK[4]; D = 3.8; u0, u1, v0, v1 = np.load(TX+"log_r5.npy"); th = write_page("log_r1", "log_r5", (v1-.03, v0+.03))
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] in ("pc", "pt", "pl"): bpy.data.objects.remove(o, do_unlink=True)
    A = Actor("sweater", hide_head=True); g = obj("pen", None); g.rotation_mode = "QUATERNION"; pencil((0, 0, 0), (0, 0, .155), parent=g); A.place(1.62, -1.06, FLOOR, 180); K = [0, .16, .30, .46, .52, .60, .78, 1.]
    def upd(t):
        q = np.clip((t-.45)/2.1, 0, 1)*7; i = min(6, int(q)); e = lerp(K[i], K[i+1], sm(.1, .9, q-i)); on = .45 < t < 2.55; u = lerp(u0, u1, e); lift = .010*sm(2.6, 3.0, t)+(.0025*math.sin(math.pi*(q-i)/.16) if on and q-i < .16 else 0); th.default_value = u+.004 if t > .45 else 0.
        px, py = u*.205, ((v0+v1)/2-.5)*.285+.0036*math.sin(q*9.5)*on; a = .03; tip = V(1.62+px*math.cos(a)-py*math.sin(a), -.55+px*math.sin(a)+py*math.cos(a), z+.0205+lift); A.desk(head=(0, 30, 0), spine=20, reach=False); A.reach("L", A.local(V(1.41, -.66, z+.040)), (1, .8, -.7), mh.rot((0, 0, 1), -34)@mh.rot((0, 1, 0), 62)); d = yawm(180)@A.pen("R", A.local(tip), ext=.034); A.done(); g.location = tip; g.rotation_quaternion = Vector(d).to_track_quat("Z", "Y")
    return dict(dur=D, mode="anim", step=2, more=list(range(9, 75)), upd=upd, cam=lambda t: dict(loc=PUSH((1.60, -.665, z+.335), (1.605, -.650, z+.315), t, D), to=(1.690, -.492, z), lens=48, dof=(1.68, -.47, z+.02), fstop=2.8), spp=32, w=1440)
def write_page(a, b, rows):
    """오른쪽 면: 글씨가 써지는 만큼만 드러남. 반환: 드러난 폭(0~1) 소켓"""
    m = pic("wr", TX+a+".png", .85, .12); n = N(m); p = n.n.get("Principled BSDF"); uv = n.uv(); x = n("ShaderNodeSeparateXYZ", {0: uv}).outputs; v = n("ShaderNodeValue").outputs[0]; k = n.math("MULTIPLY", n.math("LESS_THAN", x[0], v), n.math("MULTIPLY", n.math("GREATER_THAN", x[1], rows[0]), n.math("LESS_THAN", x[1], rows[1]))); n.set(p, "Base Color", n.mix(k, n.img(TX+a+".png", uv).outputs[0], n.img(TX+b+".png", uv).outputs[0]))
    for o in bpy.data.objects:
        if o.name.startswith("pg") and o.data and o.data.materials and o.data.materials[0].name.startswith("pgm"+a): o.data.materials[0] = m
    return v
ST14 = ((0., 34), (1.5, 29), (2.7, 24), (3.8, 19), (4.8, 14))
def S14(k=0):
    """같은 창문, 줄어드는 발자국, 가까워지는 나무. 그녀는 고개를 숙이고 적고 있다"""
    n = ST14[k][1]; m = (36-n)*5; master(21+m//60, m % 60, n, head=(0, 26, 0), spine=17); return dict(dur=6.4, mode="states", states=[a for a, _ in ST14], cam=lambda t: dict(MC, loc=MC2), spp=72, fx=lambda t: dict(haze=NHZ))
def S14b():
    """36 x 5 = 180. 자정"""
    room(time_=(22, 56, 0), hang=8, pages=("log_l", "log_sum")); night(); z = DESK[4]; D = 5.4; [bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects) if o.name.split(".")[0] in ("pc", "pt", "pl")]
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((1.60, -.88, z+.36), (1.625, -.905, z+.275), t, D), to=PUSH((1.715, -.575, z), (1.712, -.632, z), t, D), lens=46, dof=PUSH((1.71, -.58, z+.015), (1.71, -.65, z+.015), t, D), fstop=2.8), step=36, spp=64)
def S14c():
    """시계와 문"""
    room(time_=(22, 58, 20), hang=13); night(); D = 3.6; light("SPOT", (1.0, -2.6, 1.0), 20, (1, .62, .34), .05, (0, 0, FLOOR+2.0), spot_size=.7, spot_blend=1.)
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.10, -2.45, 1.30), (.08, -2.25, 1.32), t, D), to=(0, 0, 1.90), lens=33), step=30, spp=64)
def S15():
    """바람은 없다: 얼어붙은 풍속계"""
    night(lamp=False, amb=2.2); surround(500); cabin_out(0, snow=snow_mat()); m = iron("anm", (.17, .18, .19), .5); fr = snow_mat(); x, y, z = -2.2, -2.0, 6.4; cyl("mast", (x, y, 2.4), (x, y, z), .024, m, 14); cyl("sh", (x, y, z), (x, y, z+.30), .011, m, 12); lathe("hub", [(.0001, .05), (.03, .045), (.045, .015), (.045, -.03), (.02, -.05)], m, (x, y, z+.30)); light("SPOT", (3.3, 8, 3.7), 900, (.80, .94, 1.), .05, (x, y, z), spot_size=.5, spot_blend=.6); light("AREA", (x-3, y-3, z+1.5), 14, (.35, .5, .9), 1.5, (x, y, z+.3)); light("AREA", (x-1.2, y-1.6, z+.9), 9, (.7, .85, 1.), .5, (x, y, z+.3)); rng = np.random.default_rng(2)
    for k in range(3):
        a = .55+k*2.0944; d = V(math.cos(a), math.sin(a), 0); q = V(-math.sin(a), math.cos(a), 0); cyl("arm", (x, y, z+.31), V(x, y, z+.31)+d*.235, .0055, m, 10); c = V(x, y, z+.31)+d*.285; t = np.linspace(0, np.pi/2, 12); o = lathe("cup", [(max(1e-4, .058*math.sin(b)), -.058*math.cos(b)) for b in t]+[(.056, 0)]+[(max(1e-4, .054*math.sin(b)), -.054*math.cos(b)) for b in t[::-1]], m, c); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(q).to_track_quat("Z", "Y")
        it = [(np.array([c+d*rng.uniform(-.05, .05)+q*rng.uniform(-.045, 0)-V(0, 0, .035), c+d*rng.uniform(-.05, .05)-V(0, 0, rng.uniform(.07, .15))]), np.array([.0042, .0006])) for _ in range(7)]+[(np.array([p := V(x, y, z+.306)+d*rng.uniform(.05, .23), p-V(0, 0, rng.uniform(.03, .10))]), np.array([.0034, .0005])) for _ in range(9)]; tubes("ic", it, mat("ice", (.75, .85, .95), .08, trans=.8), 7); it2 = [(np.array([V(x, y, z+.317)+d*s for s in (.03, .10, .17, .235)]), np.array([.004, .0085, .0075, .004]))]; tubes("sn", it2, fr, 9, smooth=True)
    D = 6.8; return dict(dur=D, cam=lambda t: dict(loc=PUSH((x+1.30, y+1.75, z-.36), (x+1.20, y+1.62, z-.33), t, D), to=(x+.02, y, z+.285), lens=46, dof=(x, y, z+.3), fstop=2.8), step=40, spp=72)
def flash(P=170., size=26, blend=.55): l = light("SPOT", (0, 0, 1), P, (1, .88, .66), .014, spot_size=math.radians(size), spot_blend=blend); return l
def aimlight(l, p, tg): l.location = p; l.rotation_euler = Vector(V(*tg)-V(*p)).to_track_quat("-Z", "Y").to_euler()
def S16():
    """깃발을 따라 어둠 쪽으로. 앞에 서 있는 나무"""
    night(moon=.016); field(12, fine=[(-.8, .8, 9, 17.5, .012)]); tree_like(-.10, 20.2, fat=1.45); A = Actor("hood"); L = flash(260, 24); D = 7.8; v = .80; y0 = 6.6
    def fl(t): d = t*v; return V(1.26, y0+d+.56, .985), V(lerp(.6, .1, .5+.5*math.sin(t*1.1)), y0+d+3.4+.5*math.sin(t*.7), 0)
    def upd(t):
        d = t*v; A.place(1.02, y0+d, -.035, 180).walk((d/1.24) % 1, .62, head=(-7+5*math.sin(t*.8), 4, 0)); A.reach("R", V(-.24, -.42, 1.0-A.fz), (-1, .8, -.6), mh.rot((1, 0, 0), -70)); A.done(); aimlight(L, *fl(t))
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(.12+.03*math.sin(t*2.6), y0-2.9+t*v*.93, 1.62+.02*math.sin(t*5.2)), to=(.50, y0+7+t*v*.95, 1.12), lens=30, dof=3.2, fstop=2.8), spp=22, w=1280, fx=lambda t: dict(haze=((.0060, .0100, .0210), 24, 36, .72), beam=[dict(P=fl(t)[0], A=fl(t)[1]-fl(t)[0], inner=5, outer=12, k=.0035, far=16.)], breath=[dict(p=(1.02, y0+t*v+.20, 1.29), puffs=(.3, 1.9, 3.4, 4.9, 6.3, 7.5), size=.40, dr=(-.5, -.25), col=(.040, .046, .056), k=.35)]))
EYE = (.36, 15.7, 1.52)
def S18():
    """나무가 아니다"""
    night(amb=.22); field(12, fine=[(-.9, 1.7, 16.2, 22.5, .008)], boots=False, refl=.12, depth=.078); stand(12, .75, z=-.050, arms=((1, 9, 2), (2, 5, 4))); L = flash(170, 21, .6); eye = V(*EYE); f1 = print_pos(11); D = 14.6
    f0 = print_pos(10); K = [(0, (f0[0]+.10, f0[1]-.02, .0)), (1.7, (f0[0]+.13, f0[1]+.05, .0)), (3.1, (.20, f1[1]+.02, .02)), (6.1, (.20, f1[1]+.02, .05)), (9.3, (.13, f1[1]-.10, .74)), (10.0, (.12, f1[1]-.10, .82)), (11.8, (.15, f1[1]-.08, .60)), (14.6, (.18, f1[1]-.05, .34))]
    def tg(t):
        for (a, p), (b, q) in zip(K[:-1], K[1:]):
            if a <= t <= b: return lerp(V(*p), V(*q), sm(a, b, t))
        return V(*K[-1][1])
    def upd(t): j = V(math.sin(t*7.1)+.6*math.sin(t*11.3), 0, math.sin(t*8.7+1)+.5*math.sin(t*13.9))*(.008+.012*sm(5, 7, t)); aimlight(L, eye+V(.17, .22, -.36), tg(t)+j)
    def cam(t): g = tg(t); s = V(.012*math.sin(t*1.9), 0, .010*math.sin(t*2.7+1)); return dict(loc=eye+s, to=lerp(V(.34, lerp(18.4, 20.2, sm(1.6, 3.2, t)), .30), g, .66)+s*.5, lens=lerp(33, 45, sm(2.4, 8, t)), dof=float(np.linalg.norm(g-eye)), fstop=2.8)
    return dict(dur=D, segs=[(0, 3.84, 2), (3.84, 14.6, 3)], mode="anim", step=2, upd=upd, cam=cam, spp=24, w=1280)
def S19():
    """올려다보지 않는 얼굴"""
    night(amb=1.5); A = Actor("hood", mh.face(open_=.62, inner=.9, mouth=.07)); D = 8.4; surround(300); L1 = light("AREA", (0, 0, 0), 1.35, (1, .84, .62), .14); L2 = light("AREA", (0, 0, 0), 1.5, (.45, .65, 1), .5); y = 15.9
    def upd(t):
        tr = .5*math.sin(t*19)+.35*math.sin(t*31); up_ = sm(3.3, 3.8, t)*(1-sm(4.5, 4.7, t)); br = math.sin(t*2.9); A.place(1.05, y, 0, 180).base(arms=36, head=(2+.25*tr, 9-2.5*up_+.3*br, .6*math.sin(t*.7)), spine=5, breath=1.1*br, look=(1.5*math.sin(t*.9), 7-10*up_+.5*math.sin(t*3.1))); A.done(); e = A.world(A.B.at("eye.L")*.5+A.B.at("eye.R")*.5); fl = 1+.10*math.sin(t*8.3)*math.sin(t*3.1); L1.data.energy = 1.35*fl; L1.location = e+V(-.10, .62, -.50); L1.rotation_euler = Vector(e-V(*L1.location)).to_track_quat("-Z", "Y").to_euler(); L2.location = e+V(.55, -.55, .30); L2.rotation_euler = Vector(e-V(*L2.location)).to_track_quat("-Z", "Y").to_euler()
    A.place(1.05, y, 0, 180).base().done(); e0 = A.world(A.B.at("eye.L")*.5+A.B.at("eye.R")*.5)+V(0, .02, -.02); return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH(e0+V(-.26, 1.02, -.03), e0+V(-.22, .86, -.03), t, D), to=e0+V(.0, 0, -.012), lens=56, dof=float(np.linalg.norm(V(-.24, .92, 0))), fstop=2.2), spp=36, w=1440)
def S20(n=11):
    """불이 꺼졌다 켜지면, 한 걸음 가까이"""
    night(amb=.22); field(n, fine=[(-.7, 2.2, 14.8, 23, .009)], boots=False, refl=.12, depth=.078); stand(n, .75, z=-.050, arms=((1, 5, 3), (2, 8, 2))); L = flash(150, 23, .6); eye = V(*EYE); f1 = print_pos(n-1); D = 3.6
    def upd(t): j = V(math.sin(t*7.1)+.6*math.sin(t*11.3), 0, math.sin(t*8.7+1)+.5*math.sin(t*13.9))*.016; aimlight(L, eye+V(.17, .22, -.36), V(f1[0], f1[1]-.02, .10)+j)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=eye+V(.012*math.sin(t*2.9), -.14*sm(.1, .6, t), .010*math.sin(t*3.7+1)), to=(f1[0]+.22, f1[1]+.42, .22), lens=36, dof=2.1, fstop=2.8), spp=24, w=1280)
def S21():
    """뒤꿈치가 이쪽을 향해 있다"""
    night(amb=.4); field(11, fine=[(-.9, 1.4, 16.4, 21.5, .006)], boots=False, close=True, depth=.078); stand(11, .42, z=-.050); f1 = print_pos(10); L = flash(150, 30, .6); aimlight(L, (f1[0]+1.25, f1[1]-1.55, .95), (f1[0]+.03, f1[1]+.05, .0)); D = 6.4
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((f1[0]+.40, f1[1]-.80, .80), (f1[0]+.43, f1[1]-.95, .82), t, D), to=(f1[0]+.05, f1[1]+.16, .02), lens=36, dof=(f1[0], f1[1]+.05, .0), fstop=2.8), step=38, spp=72)
