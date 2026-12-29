"""2막: 규칙을 알아낸다. 그리고 확인하러 나간다."""
from shots1 import *
import textures
from thing import Thing, foot as tfoot
def night(k=1., lamp=True, amb=1.): world((.0035*amb, .006*amb, .014*amb)); return lamp_pole(power=420*k) if lamp else None
def left(h, m): return int(36-((h-21)*60+m)//5)                                  # 남은 발자국 수
def stand(n, frost=.5, lamp=0., **k):
    """남은 발자국 n개일 때: 두 발이 n, n+... 이 아니라 마지막 두 자국(n-1, n) 위에 서 있음. 등은 오두막 쪽"""
    T = Thing(frost, lamp); a, b = print_pos(n-1), print_pos(n); ym = (a[1]+b[1])/2; R, L = (a, b) if a[0] > 0 else (b, a); T.pose((0, ym, 0), feet=((R[0], R[1]-ym, -.108, 0), (L[0], L[1]-ym, -.108, 0)), hip=1.31, lean=k.pop("lean", 5), arms=k.pop("arms", ((3, 2, 5), (3, 4, 4))), **k); return T
def field(n, fine=(), boots=True, wave=(), trees=700, pair=True, refl=.35, **k):
    sn = snow_mat(k.pop("close", False)); Field(range(1, n+1), pair=pair, boots=her_boots() if boots else ()).build(sn, fine=fine, **k); trees and surround(trees); fm = flag_mats(); return [flag(i, fm, refl=refl) for i in range(1, 41)]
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
def master(h, m, n, **k):
    """창문 너머의 깃발 줄. 같은 구도로 여러 번 돌아온다"""
    room(time_=(h, m, 0), hang=5, pages=k.pop("pages", ("log_l", "log_r")), rec=(0, .5, False)); night(); field(n); T = stand(n) if n > 1 else None; A = None if k.pop("alone", False) else woman_desk(head=(0, 4, 0), **k); return A, T
MC = dict(loc=(1.22, -1.86, 1.50), to=(1.44, 6, 1.10), lens=27, dof=9., fstop=2.8)
def S12():
    """아홉 시"""
    master(21, 0, 36); D = 4.6; return dict(dur=D, cam=lambda t: dict(MC, loc=PUSH(MC["loc"], (1.24, -1.70, 1.485), t, D)), step=28, spp=64)
def beamset(y, x=.35, r=2.3, power=9000.):
    p = V(x+6.5, y-15, 11.5); return light("SPOT", p, power, (1, .97, .90), .06, (x, y, 0), spot_size=2*math.atan(r/np.linalg.norm(p-V(x, y, 0))), spot_blend=.28)
def S12b():
    """쌍안경: 맨 끝 깃발 넷 옆에는 아무것도 없다. 빛 가장자리에 가느다란 나무"""
    night(lamp=False, amb=.8); field(36, fine=[(-.7, 2.5, 55, 72, .012)], refl=0); stand(36, .2); L = beamset(68.4); D = 8.6; Y = lambda t: 68.6-(68.6-62.9)*sm(1.0, 6.6, t)
    def upd(t): y = Y(t); L.location = (.35+6.5, y-15, 11.5)
    return dict(dur=D, mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=(6.2, Y(t)-17.5, 3.4), to=(.42, Y(t)+.1, .52), lens=88), spp=24, w=1440)
def S13(gone=False):
    """36번째 깃발. 발자국, 그리고 그 옆의 나무"""
    night(lamp=False, amb=.8); fl = field(35 if gone else 36, fine=[(-.9, 2.4, 58.5, 65, .009)], refl=0); stand(35 if gone else 36, .2); beamset(61.85, .42, 1.85, 7000); f36 = fl[35]; C = dict(loc=(5.6, 45.4, 2.9), to=(.46, 61.55, .62), lens=112); r0 = tuple(f36.rotation_euler)
    if not gone: return dict(dur=3.4, cam=lambda t: C, step=200, spp=96)
    def upd(t): a = math.exp(-t*.95); f36.rotation_euler = (r0[0]+.085*a*math.sin(t*8.2), r0[1]+.15*a*math.sin(t*8.2+.5), r0[2]+.25*a*math.sin(t*5.1))
    return dict(dur=9.4, mode="mixa", anim=[(0, 96)], step=2, upd=upd, cam=lambda t: C, spp=48, w=1600)
def S13c(): return S13(True)
def S13b():
    """고개를 숙여 시각을 적는다"""
    room(time_=(21, 5, 0), hang=8, pages=("log_l", "log_r1")); night(); z = DESK[4]; D = 3.6
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] in ("pc", "pt", "pl"): bpy.data.objects.remove(o, do_unlink=True)
    A = Actor("sweater"); g = obj("pen", None); pencil((0, 0, 0), (.055, -.052, .148), parent=g); hx = lambda t: 1.688+.030*sm(.5, 1.5, t)+.045*sm(1.7, 2.6, t)
    def upd(t): w = .0022*math.sin(t*23)*(.4 < t < 2.7); tip = V(hx(t)+w, -.492+.004*math.sin(t*31)*(.4 < t < 2.7), z+.0225); g.location = tip; A.place(1.60, -1.06, FLOOR, 180).desk(head=(0, 30, 0), spine=22, reach=False); A.reach("R", A.local(tip+V(.052, -.105, .062)), (-1, .8, -.7), mh.rot((0, 0, 1), 26)@mh.rot((0, 1, 0), -38)@mh.rot((1, 0, 0), -8)); A.reach("L", A.local(V(1.44, -.62, z+.045)), (1, .8, -.7), mh.rot((0, 0, 1), -34)@mh.rot((0, 1, 0), 62)); A.done()
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(1.50, -.86, z+.36), to=(1.672, -.50, z), lens=46, dof=(1.70, -.49, z+.02), fstop=2.8), spp=32, w=1440)
def S14():
    """열 시의 창문"""
    master(22, 0, 24); D = 5.2; return dict(dur=D, cam=lambda t: dict(MC, loc=PUSH((1.24, -1.70, 1.485), (1.27, -1.52, 1.47), t, D)), step=30, spp=64)
def S14b():
    """36 x 5 = 180. 자정"""
    room(time_=(22, 2, 0), hang=8, pages=("log_l", "log_sum")); night(); z = DESK[4]; D = 5.4; [bpy.data.objects.remove(o, do_unlink=True) for o in list(bpy.data.objects) if o.name.split(".")[0] in ("pc", "pt", "pl")]
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((1.60, -.87, z+.37), (1.62, -.80, z+.30), t, D), to=PUSH((1.715, -.56, z), (1.715, -.585, z), t, D), lens=46, dof=(1.71, -.56, z+.015), fstop=2.8), step=36, spp=64)
def S14c():
    """시계와 문"""
    room(time_=(22, 3, 20), hang=13); night(); D = 3.6; light("SPOT", (1.0, -2.6, 1.0), 7, (1, .62, .34), .05, (0, 0, FLOOR+2.0), spot_size=.7, spot_blend=1.)
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.10, -2.35, 1.10), (.08, -2.15, 1.12), t, D), to=(0, 0, 1.76), lens=34), step=30, spp=64)
def S15():
    """바람은 없다: 얼어붙은 풍속계"""
    night(lamp=False, amb=2.2); surround(500); cabin_out(0, snow=snow_mat()); m = iron("anm", (.05, .05, .055), .4); fr = snow_mat(); x, y, z = -2.2, -2.0, 6.4; cyl("mast", (x, y, 2.4), (x, y, z), .024, m, 14); cyl("sh", (x, y, z), (x, y, z+.30), .011, m, 12); lathe("hub", [(.0001, .05), (.03, .045), (.045, .015), (.045, -.03), (.02, -.05)], m, (x, y, z+.30)); light("SPOT", (3.3, 8, 3.7), 900, (.80, .94, 1.), .05, (x, y, z), spot_size=.5, spot_blend=.6); light("AREA", (x-3, y-3, z+1.5), 14, (.35, .5, .9), 1.5, (x, y, z+.3)); rng = np.random.default_rng(2)
    for k in range(3):
        a = .55+k*2.0944; d = V(math.cos(a), math.sin(a), 0); q = V(-math.sin(a), math.cos(a), 0); cyl("arm", (x, y, z+.31), V(x, y, z+.31)+d*.235, .0055, m, 10); c = V(x, y, z+.31)+d*.285; t = np.linspace(0, np.pi/2, 12); o = lathe("cup", [(max(1e-4, .058*math.sin(b)), -.058*math.cos(b)) for b in t]+[(.056, 0)]+[(max(1e-4, .054*math.sin(b)), -.054*math.cos(b)) for b in t[::-1]], m, c); o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(q).to_track_quat("Z", "Y")
        it = [(np.array([c+d*rng.uniform(-.05, .05)+q*rng.uniform(-.045, 0)-V(0, 0, .035), c+d*rng.uniform(-.05, .05)-V(0, 0, rng.uniform(.07, .15))]), np.array([.0042, .0006])) for _ in range(7)]+[(np.array([p := V(x, y, z+.306)+d*rng.uniform(.05, .23), p-V(0, 0, rng.uniform(.03, .10))]), np.array([.0034, .0005])) for _ in range(9)]; tubes("ic", it, mat("ice", (.75, .85, .95), .08, trans=.8), 7); it2 = [(np.array([V(x, y, z+.317)+d*s for s in (.03, .10, .17, .235)]), np.array([.004, .0085, .0075, .004]))]; tubes("sn", it2, fr, 9, smooth=True)
    D = 6.8; return dict(dur=D, cam=lambda t: dict(loc=PUSH((x+1.30, y+1.75, z-.36), (x+1.20, y+1.62, z-.33), t, D), to=(x+.02, y, z+.285), lens=46, dof=(x, y, z+.3), fstop=2.8), step=40, spp=72)
def flash(P=170., size=26, blend=.55): l = light("SPOT", (0, 0, 1), P, (1, .88, .66), .014, spot_size=math.radians(size), spot_blend=blend); return l
def aimlight(l, p, tg): l.location = p; l.rotation_euler = Vector(V(*tg)-V(*p)).to_track_quat("-Z", "Y").to_euler()
def S16():
    """깃발을 따라 어둠 쪽으로"""
    night(); field(12, fine=[(-.8, .8, 9, 17.5, .012)]); stand(12, .5); A = Actor("hood"); L = flash(260, 24); D = 7.8; v = .80; y0 = 7.2
    def upd(t):
        d = t*v; A.place(1.02, y0+d, -.035, 180).walk((d/1.24) % 1, .62, head=(-7+5*math.sin(t*.8), 4, 0)); h = A.world(V(-.24, -.42, 1.0-A.fz)); A.reach("R", A.local(h), (-1, .8, -.6), mh.rot((1, 0, 0), -70)); A.done(); p = h+V(.0, .14, .02); aimlight(L, p, (lerp(.6, .1, .5+.5*math.sin(t*1.1)), y0+d+3.4+.5*math.sin(t*.7), 0))
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(1.62+.03*math.sin(t*2.6), y0-3.1+t*v*.93, 1.78+.02*math.sin(t*5.2)), to=(.55, y0+7+t*v*.95, .82), lens=30, dof=3.2, fstop=2.8), spp=22, w=1280)
def S18():
    """나무가 아니다"""
    night(amb=.8); field(12, fine=[(-.7, 2.2, 16.6, 24.5, .009)], boots=False); stand(12, .75, arms=((1, 9, 2), (2, 5, 4))); L = flash(120, 21, .5); eye = V(1.05, 15.9, 1.52); f1 = print_pos(11); D = 14.6
    K = [(0, (1.1, 24.6, .5)), (1.4, (.75, 23.2, .45)), (2.6, (.28, f1[1]-.12, .98)), (4.0, (.24, f1[1]-.14, .93)), (5.6, (.19, f1[1]+.02, .02)), (8.4, (.19, f1[1]+.02, .04)), (10.4, (.20, f1[1]-.10, .74)), (11.1, (.20, f1[1]-.10, .80)), (12.6, (.20, f1[1]-.08, .56)), (14.6, (.20, f1[1]-.05, .30))]
    def tg(t):
        for (a, p), (b, q) in zip(K[:-1], K[1:]):
            if a <= t <= b: return lerp(V(*p), V(*q), sm(a, b, t))
        return V(*K[-1][1])
    def upd(t): j = V(math.sin(t*7.1)+.6*math.sin(t*11.3), 0, math.sin(t*8.7+1)+.5*math.sin(t*13.9))*(.008+.012*sm(5, 7, t)); aimlight(L, eye+V(.17, .22, -.36), tg(t)+j)
    def cam(t): g = tg(t); s = V(.012*math.sin(t*1.9), 0, .010*math.sin(t*2.7+1)); return dict(loc=eye+s, to=lerp(V(.35, 20.5, .55), g, .62)+s*.5, lens=lerp(34, 44, sm(2, 6, t)), dof=float(np.linalg.norm(g-eye)), fstop=2.8)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=cam, spp=24, w=1280)
def S19():
    """올려다보지 않는 얼굴"""
    night(amb=1.5); A = Actor("hood", mh.face(open_=.62, inner=.9, mouth=.16)); D = 8.4; surround(300); L1 = light("AREA", (0, 0, 0), 1.35, (1, .84, .62), .14); L2 = light("AREA", (0, 0, 0), 1.5, (.45, .65, 1), .5); y = 15.9
    def upd(t):
        tr = .5*math.sin(t*19)+.35*math.sin(t*31); up_ = sm(3.3, 3.8, t)*(1-sm(4.5, 4.7, t)); br = math.sin(t*2.9); A.place(1.05, y, 0, 180).base(arms=36, head=(2+.25*tr, 9-2.5*up_+.3*br, .6*math.sin(t*.7)), spine=5, breath=1.1*br, look=(1.5*math.sin(t*.9), 15-13*up_+.5*math.sin(t*3.1))); A.done(); e = A.world(A.B.at("eye.L")*.5+A.B.at("eye.R")*.5); fl = 1+.10*math.sin(t*8.3)*math.sin(t*3.1); L1.data.energy = 1.35*fl; L1.location = e+V(-.10, .62, -.50); L1.rotation_euler = Vector(e-V(*L1.location)).to_track_quat("-Z", "Y").to_euler(); L2.location = e+V(.55, -.55, .30); L2.rotation_euler = Vector(e-V(*L2.location)).to_track_quat("-Z", "Y").to_euler()
    A.place(1.05, y, 0, 180).base().done(); e0 = A.world(A.B.at("eye.L")*.5+A.B.at("eye.R")*.5)+V(0, .02, -.02); return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH(e0+V(-.26, 1.02, -.03), e0+V(-.22, .86, -.03), t, D), to=e0+V(.0, 0, -.045), lens=62, dof=float(np.linalg.norm(V(-.24, .92, 0))), fstop=2.2), spp=36, w=1440)
def S20(n=11):
    """불이 꺼졌다 켜지면, 한 걸음 가까이"""
    night(amb=.8); field(n, fine=[(-.7, 2.2, 14.8, 23, .009)], boots=False); stand(n, .75, arms=((1, 5, 3), (2, 8, 2))); L = flash(120, 23, .5); eye = V(1.05, 15.9, 1.52); f1 = print_pos(n-1); D = 3.6
    def upd(t): j = V(math.sin(t*7.1)+.6*math.sin(t*11.3), 0, math.sin(t*8.7+1)+.5*math.sin(t*13.9))*.016; aimlight(L, eye+V(.17, .22, -.36), V(f1[0], f1[1]-.02, .10)+j)
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=eye+V(.012*math.sin(t*2.9), -.14*sm(.1, .6, t), .010*math.sin(t*3.7+1)), to=(f1[0]+.22, f1[1]+.42, .22), lens=36, dof=2.1, fstop=2.8), spp=24, w=1280)
def S21():
    """뒤꿈치가 이쪽을 향해 있다"""
    night(amb=1.); field(11, fine=[(-.9, 1.4, 16.4, 21.5, .006)], boots=False, close=True); stand(11, .8); f1 = print_pos(10); L = flash(150, 30, .6); aimlight(L, (1.0, 15.3, 1.1), (f1[0]+.05, f1[1]+.1, .10)); D = 6.4
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((f1[0]+.34, f1[1]-1.22, .30), (f1[0]+.36, f1[1]-1.34, .31), t, D), to=(f1[0]+.10, f1[1]+.45, .16), lens=33, dof=(f1[0], f1[1]-.15, .1), fstop=2.2), step=38, spp=72)
