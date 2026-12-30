"""3막 앞: 포위. 그림자, 손, 문틈. 그리고 뒤집힌 목소리"""
from shots2 import *
FEARF = mh.face(open_=.55, inner=.9, mouth=.12)
def wall_light(P=5200., x=5.65, z=1.30): return light("SPOT", (x, 8., z), P, (.80, .94, 1.), .035, (1.7, 0, 1.42), spot_size=math.radians(24), spot_blend=.1)
def S22():
    """빗장"""
    dr = room(time_=(23, 11, 0), hang=10, bolt=0.); night(lamp=False); A = Actor("sweater", hide_head=True); D = 2.6; bz = FLOOR+1.02; light("AREA", (-.9, -1.3, 1.9), 7, (1, .62, .34), .3, (.3, -.1, bz)); light("AREA", (1.4, -.7, 1.5), 2.0, (.5, .65, 1), .3, (.3, -.1, bz))
    def upd(t):
        b = sm(.75, 1.15, t); set_door(dr, 0, b); x = -.46+.70+b*.17; r = 1-sm(0, .6, t); o = sm(1.7, 2.4, t); p = V(x+.015*r+.05*o, -.158-.12*r-.07*o, bz-.004-.05*r-.02*o); A.place(.25, -.60, FLOOR, 180).base(arms=40, spine=4, breath=.6*math.sin(t*4)); A.hold("R", A.local(p), (.50, -.62, .60), (.25, -.90, -.35), curl=(42+6*r-14*o, 48-12*r-20*o, 24), thumb=(8, 34, 26, 30), tips=True); A.done()
    return dict(dur=D, segs=[(0, .7, 2), (.7, 1.2, 1), (1.2, 2.6, 2)], mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(-.34, -.46, bz+.20), to=(.31, -.10, bz-.005), lens=44, dof=(.33, -.16, bz), fstop=2.8), spp=28, w=1440)
def S22b():
    """방 전체: 문과 시계 앞의 그녀"""
    room(time_=(23, 12, 0), hang=17, rec=(0, .5, False)); night(moon=.02, amb=1.6); field(8, trees=500); A = Actor("sweater", FEARF); D = 6.2; light("AREA", (-1.9, -.7, .5), 5, (1, .30, .07), .3, (0, -1.6, .8))
    def upd(t):
        w = sm(0, 1., t)*.35+np.clip((t-.5)/3.6, 0, 1)*.65; A.place(-.05-.42*w, -1.15-1.15*w, FLOOR, 180-6*w).walk((.62-1.05*w) % 1, .42, head=(4*math.sin(t*.7), 3, 0), arms=50, breath=1.*math.sin(t*2.1)); br = .004*math.sin(t*2.1)
        A.hold("L", V(-.105, -.135-br, 1.17-A.fz), (-1, .10, .42), (0, 1, .1), curl=(16, 26, 14), off=.012, pole=(1, .1, -.9)); A.hold("R", V(.10, -.165-br, 1.10-A.fz), (1, .10, .42), (0, 1, .1), curl=(16, 26, 14), off=.012, pole=(-1, .1, -.9)); A.done()
    return dict(dur=D, segs=[(0, 4.25, 3), (4.25, 6.2, 8)], mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=(2.42, -3.42, 1.62), to=(-.35, -.55, 1.22), lens=23, dof=3.0, fstop=5.6), spp=28, w=1280)

def mini(x, sway=0.):
    """창밖에 세운 축소 모형: 벽에 그림자를 던짐"""
    T = Thing(0., 0.); T.root.scale = (.5,)*3; T.pose((x, 1.2, .10), 180, feet=((.15, .25, 0, 0), (-.15, -.2, 0, 0)), hip=1.6, arms=((15, 2, 3), (11, 4, 9)), lean=3); return T
def S23set(sh=True):
    room(time_=(23, 40, 0), hang=1.3, lamp_on=0, stove_on=.7, rec=(0, .5, False), chairpos=((1.62, -.62, FLOOR), .0)); world((.0035, .006, .014)); wall_light(); light("AREA", (.3, -2.3, 1.9), 3.2, (.55, .72, 1.), .7, (-.14, BACK+.3, .5)); light("AREA", (-2.0, -1.2, .5), 3.0, (1, .34, .09), .3, (-.2, BACK+.3, .5))
    A = Actor("sweater", FEARF); only(light("AREA", (.5, -2.2, 1.7), 4.2, (.55, .72, 1.), .6, (-.14, BACK+.3, .7)), A); return A, (mini(9.) if sh else None)
def only(L, A):
    """이 조명은 인물만 비춤 (벽의 밝기는 그대로)"""
    c = bpy.data.collections.new("lit"); [c.objects.link(o) for o in A.P.root.children_recursive if o.type in ("MESH", "CURVES", "CURVE")]; L.light_linking.receiver_collection = c; return L
def S23():
    """그녀 위의 벽에, 그림자가 걸어 들어온다"""
    A, T = S23set(); D = 12.6; X = [(3.0, 3.18), (5.2, 2.86), (7.6, 2.52)]                      # (걸음 시각, 도착 위치)
    def upd(t):
        x = 3.75
        for a, b in X: x = lerp(x, b, sm(a, a+.42, t))
        ph = sum(sm(a, a+.42, t) for a, _ in X); bob = .035*math.sin(math.pi*(ph % 1)); T.root.location = (x, 1.2, .10+bob); T.root.rotation_euler = (0, math.radians(1.6*math.sin(ph*math.pi)), math.radians(180))
        j = sum(math.exp(-((t-a-.30)/.16)**2) for a, _ in X); w = sm(9.3, 11.3, t); e = sm(8.9, 9.5, t); A.place(-.14, BACK+.17, FLOOR, 180).sit(breath=1.0*math.sin(t*1.9)+1.2*j, head=(-6+1.5*math.sin(t*.5)-34*w, 17+3*j-27*w, 2), look=(-10*e, 8-1.5*j-14*e), knees=.4); A.done()
    return dict(dur=D, segs=[(0, 2.95, 8), (2.95, 3.5, 2), (3.5, 5.15, 8), (5.15, 5.7, 2), (5.7, 7.55, 8), (7.55, 8.1, 2), (8.1, 8.85, 8), (8.85, 11.4, 3), (11.4, 12.6, 8)], more=list(range(124, 138))+list(range(181, 196)), mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=(.34, -.34, 1.22), to=(.06, BACK, 1.13), lens=24.5, dof=3.3, fstop=5.6), spp=32, w=1440)
def S24():
    """그림과 그림자"""
    A, T = S23set(); T.root.location = (2.52, 1.2, .10); T.root.rotation_euler = (0, 0, math.radians(180)); A.place(-.14, BACK+.17, FLOOR, 180).sit(head=(-40, -10, 2), look=(-10, -6)).done(); light("AREA", (.95, -2.6, 1.9), 1.6, (1, .70, .42), .25, (.62, BACK, 1.45)); D = 12.4; z = FLOOR+1.42
    def cam(t):
        a = sm(.0, 5.6, t); b = sm(6.4, 9.4, t); p = lerp(V(.52, BACK+.62, z-.10), V(.60, BACK+.98, z+.01), a); q = lerp(V(.53, BACK, z-.12), V(.62, BACK, z+.0), a); return dict(loc=lerp(p, V(.17, BACK+2.35, z-.12), b), to=lerp(q, V(.14, BACK, z-.08), b), lens=40, dof=float(lerp(lerp(.62, .98, a), 2.35, b)), fstop=4.)
    return dict(dur=D, cam=cam, step=12, spp=56)

def S25(k=0):
    """창에 비친 얼굴. 등을 끄면, 같은 자리에 손"""
    on = k == 0; room(time_=(23, 55, 0), hang=(4 if on else .0), lamp_on=1. if on else 0, stove_on=.5, rec=(0, .5, False), dirt=.35); night(moon=.03, amb=2.2); sn = snow_mat(); Field(range(1, 2)).build(sn, strip=.05, ys=(0, 30)); surround(500); fm = flag_mats(); [flag(i, fm, refl=.1) for i in range(1, 41)]; gl = [o for o in bpy.data.objects if o.name.startswith("glass")][0]; gl.data.materials[0] = glass_mat(refl=2.6 if on else .3, dirt=.35)
    A = Actor("sweater", FEARF) if on else None
    if on: light("AREA", (2.62, -.34, 1.30), 2.2, (1, .74, .48), .12, (2.30, -.70, 1.50))
    if k == 1: T = Thing(.85, 0.); T.pose((2.52, .54, 0), 0, hip=1.62, lean=7, arms=((3, 2, 4), (4, 6, 10)), handpos=(None, (-.42, -.27, 1.665)), handrot=(None, thing.rx(-4)@thing.ry(3))); [setattr(T.o[q], "hide_render", True) for q in ("scarfe0", "scarfe1")]; light("AREA", (1.35, .62, 2.1), 5.5, (.62, .80, 1.), .16, (2.12, .30, 1.55)); light("AREA", (2.0, 1.6, 1.2), 5, (.55, .75, 1.), .3, (2.12, .30, 1.5))
    def upd(t):
        if on: A.place(2.33, -.72, FLOOR, 180+12*sm(.2, 2.2, t)).base(arms=40, head=(6-16*sm(.4, 2.4, t), 5-5*sm(.4, 2.4, t), 0), breath=1.*math.sin(t*2.3), look=(-4*sm(1.5, 2.4, t), 0)); A.reach("R", A.local(V(lerp(2.42, 2.475, sm(2.2, 3.3, t)), lerp(-.55, -.20, sm(2.2, 3.3, t)), lerp(1.0, 1.10, sm(2.2, 3.3, t)))), (-1, .6, -.6)); A.done()
    C = dict(loc=(1.60, -1.28, 1.50), to=(2.02, .0, 1.47), lens=52, dof=2.3 if on else 1.75, fstop=4.)
    return dict(dur=4.2 if on else (4.6 if k == 1 else 3.0), mode="anim" if on else "still", step=3, upd=upd, cam=lambda t: C, spp=48 if on else 160, w=1440 if on else 1920)
def S25b(): return S25(1)
def S25c(): return S25(2)
def clockset(h, m, s_, y=-.62, lens=62):
    wl = wood("wall", (.028, .016, .010), (.125, .070, .038), .6, .35); planks("fwall", (1.2, -.045, 1.9), (-1, 0, 0), (0, 0, 1), 2.4, .8, wl, .17, .022, .004, 24); box("casT", (0, -.075, 2.02+.035), (.56, .014, .055), wl); clock(h, m, s_); world((.004, .004, .006)); light("AREA", (.55, -.85, 1.85), 3.4, (1, .66, .38), .16, (0, -.07, 2.27)); light("AREA", (-.9, -.7, 2.6), .8, (.4, .6, 1), .3, (0, -.07, 2.27))
def S26(k=0):
    """자정"""
    s_ = 56+k; clockset(23+(s_ == 60), 59 if s_ < 60 else 0, s_ % 60); return dict(dur=5.6, mode="states", states=[0., 1., 2., 3., 4.], cam=lambda t: dict(loc=(.02, -.90, 2.27), to=(0, -.07, 2.318), lens=66, dof=.82, fstop=2.8), spp=72)
def S25a(k=0): clockset(23, 54, 57+k); return dict(dur=2.8, mode="states", states=[0., 1., 2.], cam=lambda t: dict(loc=(.05, -1.30, 2.18), to=(0, -.07, 2.268), lens=60, dof=1.22, fstop=2.8), spp=64)
def S27():
    """문 밑의 빛. 두 군데가 가려진다"""
    world((.0035, .006, .014)); wl = wood("floor", (.030, .018, .012), (.13, .080, .048), .42, .55); dw = wood("wall", (.028, .016, .010), (.125, .070, .038), .6, .35); ir = iron(); planks("floor", (-1.6, -3.0, FLOOR-.02), (1, 0, 0), (0, 1, 0), 3.2, 3.02, wl, .145, .02, .004, 21, cham=.003); g = .016
    planks("dleaf", (.45, -.055, FLOOR+g), (0, 0, 1), (-1, 0, 0), 1.2, .90, dw, .15, .045, .003, 5, lens=(9, 10)); box("dbk", (0, -.022, FLOOR+g+.6), (.45, .012, .6), mat("dk4", (.010, .007, .005), .9), bevel=0)
    for x in (-.51, .51): box("cas", (x, -.075, FLOOR+.6), (.05, .014, .6), dw); box("jmb", (x*.95, .0, FLOOR+.6), (.022, .075, .6), dw)
    for a, b in ((-1.6, -.5), (.5, 1.6)): planks("fw", (b, -.045, FLOOR), (-1, 0, 0), (0, 0, 1), b-a, 1.2, dw, .17, .022, .004, 24); box("ins", ((a+b)/2, -.03, FLOOR+.5), ((b-a)/2, .01, .7), mat("ins", (.01, .007, .005), .95), bevel=0)
    box("stop", (.475, -.012, FLOOR+g+.62), (.030, .010, .60), mat("ins3", (.01, .007, .005), .95), bevel=0); box("top", (0, -.03, FLOOR+1.9), (1.6, .012, .72), mat("ins2", (.01, .007, .005), .95), bevel=0); plane("yard", (0, 2.2, FLOOR-.06), 3, 2.1, mat("sn", (.8, .83, .88), .9)); light("AREA", (.25, 2.6, FLOOR+.42), 210, (.80, .92, 1.), .22, (.0, 0, FLOOR)); light("AREA", (-1.7, -1.2, FLOOR+.5), .8, (1, .32, .08), .25, (-.3, -.4, FLOOR)); bk = mat("blk", (.01, .01, .01), .9); B = [box("ft", (x, .10, FLOOR+.05), (.080, .16, .12), bk, bevel=.02) for x in (-.17, .17)]; S_ = [(2.6, 0), (4.4, 1)]; D = 13.4
    def upd(t):
        for a, i in S_: k = sm(a, a+.30, t); B[i].location = ((-.17, .17)[i], .10, FLOOR+.05+.30*(1-k)); B[i].hide_render = t < a
    return dict(dur=D, mode="mixa", anim=[(int(2.5*24), int(3.1*24)), (int(4.3*24), int(4.9*24))], step=1, upd=upd, cam=lambda t: dict(loc=(.34, -1.30, FLOOR+.085), to=(-.02, 0, FLOOR+.10), lens=40, dof=1.28, fstop=2.8), spp=64, w=1600)

# ------------------------------------------------------------ 자정 이후
def dark(t=(0, 0, 0), stove_=.6, hang=1.0, lamp_on=0, **k):
    """불 꺼진 방. 문 밑의 빛은 두 군데가 막혀 있음"""
    dr = room(time_=t, hang=hang, lamp_on=lamp_on, stove_on=stove_, rec=k.pop("rec", (0, .5, False)), chairpos=k.pop("chairpos", ((1.70, -.62, FLOOR), -.25)), **k); world((.007, .012, .028)); return dr
def gapline(k=6., feet=True, y=-.0625):
    """문 밑으로 새는 빛줄기"""
    m = emat("gap", (.80, .92, 1.), k); X = [(-.455, -.255), (-.085, .085), (.255, .455)] if feet else [(-.455, .455)]
    for a, b in X: box("gapl", ((a+b)/2, y, FLOOR+.009), ((b-a)/2, .001, .006), m, bevel=0); light("AREA", ((a+b)/2, y-.02, FLOOR+.03), .35*k/6*(b-a)/.2, (.80, .92, 1.), (.2, .03), ((a+b)/2, y-.6, FLOOR))
def dial_glow():
    """무전기 눈금판 밝기 조절 함수"""
    ms = [m for m in bpy.data.materials if m.name.startswith(("scl", "ld"))]
    def f(k):
        for m in ms:
            for n in m.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED": n.inputs["Emission Strength"].default_value = .9*k
                elif n.type == "EMISSION": n.inputs["Strength"].default_value = 6*min(k, 2)
    return f
def talk(t, seed=0): return .5+.5*math.sin(t*23+seed)*math.sin(t*7.3+1)+.25*math.sin(t*51)
def S28():
    """꺼 둔 무전기가 켜진다. 문 밖의 것이 말한다"""
    dark(); night(moon=.03, amb=2.0); field(0, trees=400); gapline(); g = dial_glow(); A = Actor("sweater", FEARF); L = light("AREA", (1.15, -.60, FLOOR+1.02), 0, (1, .60, .22), .20, (-.15, -1.5, 1.45)); light("AREA", (-1.9, -.7, .5), 3, (1, .30, .07), .3, (-.2, -1.6, .8)); D = 5.4
    def upd(t):
        on = sm(.55, .62, t); f = on*(.75+.35*talk(t)); g(.12+2.6*f); L.data.energy = .02+7.5*f; j = sm(.62, .74, t)*(1-sm(.80, 1.5, t)); w = sm(1.0, 1.9, t); b = math.sin(t*3.3); A.place(-.26-.10*sm(.7, 1.3, t), -1.62-.12*sm(.7, 1.3, t), FLOOR, 176-16*w).base(arms=52, head=(-46*w, 1-5*j, 0), spine=2+5*j, breath=1.3*b, look=(-10*w, 0)); br = .004*b
        A.hold("L", V(-.105, -.135-br, 1.17-A.fz+.03*j), (-1, .10, .42), (0, 1, .1), curl=(16, 26, 14), off=.012, pole=(1, .1, -.9)); A.hold("R", V(.10, -.165-br, 1.10-A.fz+.03*j), (1, .10, .42), (0, 1, .1), curl=(16, 26, 14), off=.012, pole=(-1, .1, -.9)); A.done()
    return dict(dur=D, segs=[(0, .5, 6), (.5, .92, 1), (.92, 5.4, 3)], mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH((.52, -3.56, 1.42), (.50, -3.44, 1.40), t, D), to=(.38, 0, .90), lens=27.5, dof=2.4, fstop=4.), spp=26, w=1280)
def S29():
    """테이프를 거꾸로 돌린다"""
    dark(lamp_on=.45, hang=.8, chairpos=((1.2, -1.6, FLOOR), .6)); night(moon=.03, amb=2.0); z = DESK[4]; st = dict(g=None); light("AREA", (2.62, -.62, z+.55), .8, (1, .66, .36), .2, (2.3, -.35, z+.08)); light("AREA", (1.7, -.3, z+.7), .5, (.5, .7, 1.), .3, (2.3, -.35, z+.08)); A = Actor("sweater", hide_head=True); D = 9.0; c = V(2.30, -.40, z+.001); rz = -.10; R2 = np.array([[math.cos(rz), -math.sin(rz)], [math.sin(rz), math.cos(rz)]]); ce = V(*(c[:2]+R2@V(-.103, .055)), z+.103)
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] == "rec": [bpy.data.objects.remove(q, do_unlink=True) for q in list(o.children_recursive)]; bpy.data.objects.remove(o, do_unlink=True); break
    T0, T1, T2, T3 = 1.5, 2.5, 5.2, 6.6                                              # 손이 닿음, 돌리기 시작, 놓음, 재생 단추
    def ang(t): return math.radians(150*sm(T1, T2-.2, t))+(max(0, t-T3)**2/.5*.5 if t < T3+.5 else (t-T3)-.25)*2.2
    def upd(t):
        if st["g"]: [bpy.data.objects.remove(q, do_unlink=True) for q in list(st["g"].children_recursive)]; bpy.data.objects.remove(st["g"], do_unlink=True)
        a = ang(t); vu = -38+(24*talk(t) if t < 3.2 else 0)*(1-sm(2.6, 3.2, t))+sm(T3+.6, T3+.9, t)*(22+16*talk(t, 2)); st["g"] = recorder(c, rz, a*.055/.0661*1., .5, t > T3, vu=vu)
        k = sm(.5, T0, t); off = sm(T2, T2+.5, t); pr = sm(T3-.35, T3-.05, t)*(1-sm(T3+.25, T3+.8, t)); th = math.radians(-172)+math.radians(150*sm(T1, T2-.2, t)); p = ce+V(math.cos(th)*.058, math.sin(th)*.058, .004+.05*(1-k)+.045*off); key = V(*(c[:2]+R2@V(-.090, -.128)), z+.100); p = lerp(p, key, sm(T2+.4, T3-.3, t)); p = p+V(.02, -.16, .06)*(1-k)+V(.05, -.10, .06)*sm(T3+.3, T3+1.1, t)+V(0, 0, .012)*(sm(T2+.4, T3-.3, t)-pr); A.place(2.10, -.90, FLOOR, 180).base(arms=40, spine=36); A.hold("R", A.local(p), (-.05, -.80, -.55), (0, -.50, -.86), curl=(20, 38, 22), thumb=(8, 30, 22, 26), tips=True); A.done()
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH((1.775, -.60, z+.43), (1.815, -.585, z+.395), t, D), to=(2.250, -.425, z+.075), lens=34, dof=(2.20, -.38, z+.09), fstop=2.8), spp=26, w=1280)
def S30():
    """테이프가 말한다. 얼굴"""
    dark(lamp_on=.0, hang=.6, chairpos=((1.0, -1.7, FLOOR), .6)); night(moon=.03, amb=2.0); A = Actor("sweater", None).exprs(mh.face(open_=.62, inner=.9, mouth=.05), mh.face(open_=.90, inner=.85, brow=.40, mouth=.075), mh.face(open_=.30, inner=1.0, brow=.10, mouth=.05)); z = DESK[4]; D = 9.4; x, y = 2.12, -1.24; A.place(x, y, FLOOR, 180).base(spine=12).done(); e0 = A.world((A.B.at("eye.L")+A.B.at("eye.R"))/2)
    light("SPOT", (2.92, -.72, z+.46), 17, (1, .64, .32), .06, e0+V(0, 0, -.03), spot_size=.9, spot_blend=1.); light("AREA", (1.30, -.45, 1.75), 2.4, (.48, .68, 1.), .45, e0); light("AREA", (1.2, -2.2, 1.9), 3.4, (1, .42, .16), .4, e0)
    def upd(t):
        a = sm(2.2, 2.7, t); b = sm(4.6, 6.4, t); A.expr(1-a, a*(1-b), a*b); n = math.sin(t*2.6)*(1-.8*a+.5*b); up_ = sm(6.0, 7.4, t); A.place(x, y, FLOOR, 180).base(arms=36, head=(-3+20*up_, 8-4*a-3*up_+.2*n, 2*up_), spine=12-2*a, breath=1.0*n, look=(-3+11*up_, 17-6*a-7*up_)); A.done()
    return dict(dur=D, segs=[(0, 2.1, 5), (2.1, 2.8, 2), (2.8, 4.6, 5), (4.6, 7.5, 3), (7.5, 9.4, 5)], mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH(e0+V(-.28, .74, -.10), e0+V(-.22, .60, -.085), t, D), to=e0+V(-.01, 0, -.024), lens=45, dof=float(PUSH(V(.76, 0, 0), V(.62, 0, 0), t, D)[0]), fstop=2.4), spp=32, w=1280)
def opening(t):
    """빗장을 푼 문이 열리는 각도. t=0이 S31에서 S32로 넘어가는 컷 (움직이는 중에 컷이 넘어감)"""
    return 94*sm(-.4, 2.8, t)
def grip(a, y=-.104):
    """문이 a도 열렸을 때 문고리를 쥐는 자리"""
    a = math.radians(a); x = .80; return V(-.46+x*math.cos(a)+y*math.sin(a), y*math.cos(a)-x*math.sin(a), FLOOR+.91)
def S31():
    """빗장을 연다"""
    dr = room(time_=(0, 2, 0), hang=1.6, bolt=1., lamp_on=0, stove_on=.7); night(); field(0, trees=0); A = Actor("sweater", hide_head=True); D = 4.6; bz = FLOOR+1.02; light("AREA", (-.9, -1.3, 1.9), 2.2, (1, .62, .34), .3, (.3, -.1, bz)); light("AREA", (1.4, -.7, 1.5), 2.6, (.5, .65, 1), .3, (.3, -.1, bz))
    def upd(t):
        b = 1-sm(1.5, 1.95, t); a = opening(t-D); set_door(dr, a, b); x = -.46+.70+b*.17; r = 1-sm(.1, 1.1, t); o = sm(2.3, 3.1, t); p = lerp(V(x+.015*r, -.158-.12*r, bz-.004-.05*r), grip(a), o)+V(0, -.055*math.sin(math.pi*o), 0); tr = .0022*math.sin(t*47)*math.sin(t*6)*(1-o*.5); A.place(.25, -.62, FLOOR, 180).base(arms=40, spine=4, breath=.6*math.sin(t*3)); A.hold("R", A.local(p+V(tr, 0, tr)), (.50, -.62, .60-.5*o), (.25, -.90, -.35), curl=(42+6*r+14*o, 48-12*r+8*o, 24), thumb=(8, 34, 26, 30), tips=True); A.done()
    return dict(dur=D, segs=[(0, 1.45, 2), (1.45, 2.0, 1), (2.0, 2.3, 3), (2.3, 3.15, 2), (3.15, 4.6, 5)], more=list(range(55, 71))+list(range(101, 110)), mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=PUSH((-.36, -.62, bz+.20), (-.33, -.56, bz+.17), t, D), to=(.31, -.10, bz-.03), lens=40, dof=(.33, -.16, bz), fstop=2.8), spp=26, w=1280)
def ribbon(name, P, w, m, wave=.006, end=0., seed=0, lat=(1, 0, 0), th=.008, uk=.25):
    """길을 따라 놓인 목도리 천. end: 해진 정도(0~1)"""
    from scipy.interpolate import CubicSpline; P = np.array(P, float); d = np.append(0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))); k, n = 90, 25; q = np.linspace(0, 1, k); C = CubicSpline(d/d[-1], P)(q); x = np.linspace(-1, 1, n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = np.asarray(lat, float); L = L[None]-T*(T@L)[:, None]; L /= np.linalg.norm(L, axis=1, keepdims=True); N_ = np.cross(T, L); rng = np.random.default_rng(seed); W_ = w*(1+.06*np.sin(q*9+seed)); h = wave*(np.sin(x[None]*4.2+q[:, None]*7+seed)+.6*np.sin(x[None]*9-q[:, None]*13)+.5*np.sin(q[:, None]*29+seed)); X = C[:, None]+L[:, None]*(x[None]*W_[:, None])[..., None]+N_[:, None]*h[..., None]; i = np.arange(k*n).reshape(k, n); f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1)
    e = 1-.13*end*rng.random(n-1)**.7; keep = (q[1:, None] < e[None]) & ~(rng.random((k-1, n-1)) < .010*end); o = mesh(name, X.reshape(-1, 3)+rng.normal(0, .0006*end, (k*n, 3)), f[keep], m, uv=np.stack([np.repeat(q, n)*uk, np.tile(np.linspace(0, .12, n), k)], 1), fuv=f[keep], sub=1); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = th
    c = 44; fx = rng.uniform(0, n-1.01, c); j = fx.astype(int); r0 = np.minimum((e[j]*(k-1)).astype(int), k-1); a = X[r0, j]*(1-(fx-j))[:, None]+X[r0, j+1]*(fx-j)[:, None]; s_ = np.linspace(0, 1, 7); ln = .040*(1+.25*rng.normal(0, 1, (c, 1)))*(1 if not end else rng.uniform(.3, 1.9, (c, 1))); F_ = a[:, None]+np.stack([(rng.normal(0, .010, (c, 1))*s_[None]**1.4), rng.normal(0, .008, (c, 1))*s_[None], -ln*s_[None]], -1); people.strands(name+"fr", F_, .0012*np.ones(7)[None], people.knit(name+"frm", KN[name][0], 420)); return o
import people
KN = {"new": ((.42, .018, .014), (.62, .52, .38)), "old": ((.17, .030, .024), (.40, .35, .27))}
def knitband(kind, a, b, uk=.25, w=.022, L=1.): c, bc = KN[kind]; return people.knit("rb"+kind, c, 420, bands=[(a*uk, (a+w/L)*uk), (b*uk, (b+w/L)*uk)], bcol=bc)
def lamptrack(T, upd, D, n=45):
    """등 얼굴의 위치와 방향을 미리 훑어 둠 (빛줄기 효과용)"""
    ts = np.linspace(0, D, n); P, A = [], []
    for t in ts: upd(t); M = Matrix.LocRotScale(T.root.location, T.root.rotation_euler.to_quaternion(), T.root.scale)@Matrix.LocRotScale(T.hd.location, T.hd.rotation_quaternion, None); p = np.array(M@Vector((0, .07, 0))); P.append(p); A.append(np.array(M@Vector((0, 1.07, 0)))-p)
    P, A = np.array(P), np.array(A); f = lambda X, t: np.array([np.interp(t, ts, X[:, i]) for i in range(3)]); return lambda t: (f(P, t), f(A, t)/np.linalg.norm(f(A, t)))
def S32():
    """문이 열린다. 문틀을 꽉 채운 검은 등"""
    dr = room(time_=(0, 3, 0), hang=.7, bolt=0., lamp_on=0, stove_on=.7, chairpos=((1.70, -.62, FLOOR), -.25)); night(moon=.02, amb=1.8); field(0, fine=[(-1., 1., .25, 2.4, .011)], trees=600); T = Thing(.6, 0.); A = Actor("sweater", FEARF); D = 11.0; F_ = ((.17, 0, -.150, 0), (-.17, 0, -.150, 0)); light("AREA", (-1.9, -.9, .55), 3.5, (1, .30, .07), .3, (-.3, -1.6, 1.)); light("AREA", (1.9, .9, 2.0), 7, (.62, .80, 1.), .35, (.1, .95, 1.4)); light("AREA", (.75, -1.7, 1.25), 5, (1, .56, .28), .4, (0, .95, 1.55))
    from scipy.interpolate import PchipInterpolator as PC
    K = [-.4, 0, .35, .7, 1.0, 1.3, 1.7, 2.1, 2.6, 3.5]; G = lambda t, o: grip(opening(t), -.142)[:2]+np.array(o); path = PC(K, [G(-.4, (-.21, -.42)), G(0, (-.21, -.42)), G(.35, (-.22, -.44)), G(.7, (-.235, -.46)), G(1.0, (-.24, -.475)), G(1.3, (-.235, -.49)), (-.325, -1.31), (-.34, -1.40), (-.34, -1.44), (-.34, -1.44)])
    ST = dict(L=[(-9, -8.9), (.05, .42), (.92, 1.32), (1.75, 2.15)], R=[(-9, -8.9), (.50, .88), (1.36, 1.74), (2.2, 2.55)])                       # 발을 떼고 딛는 시각: 뒤로 네댓 걸음
    def foot(sd, t):
        """디딘 발은 바닥에 붙어 있고 몸만 지나감. 몸 좌표의 (앞뒤좌우 이동, 높이)"""
        q = ST[sd]; pos = lambda i: path(np.clip((max(q[i][1], -.4)+(q[i+1][0] if i+1 < len(q) else 3.5))/2, -.4, 3.5)); i = max(k for k, (a, b) in enumerate(q) if t >= a); a, b = q[i]; u = np.clip((t-a)/(b-a), 0, 1); w = pos(i) if i == 0 else lerp(pos(i-1), pos(i), sm(0, 1, u)); d = w-path(t); return (-d[0], -d[1], .05*math.sin(math.pi*u), 0)
    def upd(t):
        an = opening(t); set_door(dr, an, 0); k = sm(6.6, 10.6, t); T.lamp(1.0*sm(6.2, 7.0, t), 900.); T.pose((0, .98, 0), 0, feet=F_, hip=1.36, lean=3+3*k, tyaw=-62*k, head=(-92*sm(6.4, 10.0, t), 10*k, 0), arms=((4, 2+3*k, 4), (4, 3-4*k, 5))); b = math.sin(t*3.1)
        x, y = path(min(t, 3.5)); g = sm(1.25, 2.05, t); A.place(x, y, FLOOR, 180-4*sm(.6, 2.2, t)).base(arms=44, head=(0, 5-7*sm(.4, 1.4, t)-5*sm(1.4, 2.6, t), 0), breath=1.2*b, spine=9-10*sm(.3, 1.9, t)); A.feet(foot("L", t), foot("R", t))
        if g < 1: A.let_go("R", g, lambda: A.hold("R", A.local(grip(an)), (.50, -.62, .10), (.25, -.90, -.35), curl=(56, 56, 24), thumb=(8, 34, 26, 30), tips=True))
        A.done()
    lt = lamptrack(T, upd, D)
    return dict(dur=D, segs=[(0, .8, 1), (.8, 1.8, 2), (1.8, 6.1, 8), (6.1, 10.7, 3)], more=list(range(0, 40))+list(range(40, 68, 2)), mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH((.36, -3.30, 1.44), (.30, -2.92, 1.42), t, D), to=(.14, 0, 1.22), lens=27, dof=3.6, fstop=4.), spp=26, w=1280, fx=lambda t: dict(haze=((.012, .020, .040), 4.6, 9, .85), beam=[dict(P=lt(t)[0], A=lt(t)[1], inner=22, outer=58, k=.055*sm(6.2, 7.2, t), col=(1, .60, .26), far=22.)]))
def S33():
    """따뜻한 빛 속의 얼굴"""
    room(time_=(0, 3, 0), hang=.9, bolt=0., ang=94, lamp_on=0, stove_on=.7, chairpos=((1.70, -.62, FLOOR), -.25)); night(moon=.02, amb=1.8); A = Actor("sweater", None).exprs(mh.face(open_=.85, inner=.85, brow=.2, mouth=.11), mh.face(open_=.45, inner=1.0, mouth=.10, corner=.12), mh.face(open_=.12, inner=.95, mouth=.07, corner=.30)); D = 8.6; x, y = -.20, -1.30; A.place(x, y, FLOOR, 180).base().done(); e0 = A.world((A.B.at("eye.L")+A.B.at("eye.R"))/2); L = light("AREA", (0, 0, 2), 0, (1, .60, .26), .43, e0); L.data.shape = "DISK"; C_ = light("AREA", (1.0, .5, 2.1), 5.5, (.62, .80, 1.), .4, e0); light("AREA", (-1.7, -1.9, .7), 5, (1, .30, .07), .3, e0)
    def upd(t):
        a = sm(1.4, 3.0, t); b = sm(4.4, 6.8, t); k = sm(.2, 2.6, t); dn = sm(3.2, 6.2, t); p = lerp(lerp(V(1.5, .95, 2.35), V(.05, .55, 2.35), k), V(-.10, -.06, 1.86), dn); L.location = p; L.rotation_euler = Vector(e0-p).to_track_quat("-Z", "Y").to_euler(); L.data.energy = 19*sm(0, 1.4, t)*(1-.45*dn); C_.data.energy = 5.5*(1-.7*k); A.expr(1-a, a*(1-b), a*b); n = math.sin(t*2.7)*(1-.4*b); A.place(x, y, FLOOR, 180).base(arms=36, head=(-4+5*k, -4-8*k+9*dn+.2*n, 0), spine=-1+2*dn, breath=1.1*n, look=(-6*(1-k), -9*k+5*dn)); A.done()
    return dict(dur=D, segs=[(0, 8.6, 4)], mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH(e0+V(.27, .98, -.06), e0+V(.20, .74, -.05), t, D), to=e0+V(.012, 0, -.022), lens=50, dof=float(PUSH(V(1.0, 0, 0), V(.76, 0, 0), t, D)[0]), fstop=2.4), spp=32, w=1280, fx=lambda t: dict(breath=[dict(p=(x+.01, y+.14, e0[2]-.035), puffs=(.9, 3.3, 6.0), size=.17, dr=(.42, -.34), col=(.13, .085, .05), k=.15, nz=.15)]))
def S33b():
    """같은 목도리"""
    night(lamp=False, amb=1.5); D = 5.0; A = Actor("sweater", hide_head=True); y0 = -.78; T = Thing(.45, 0.); T.pose((0, .62, 0), 180, hip=1.30, lean=4, arms=((9, -4, 3), (9, -4, 3))); [setattr(T.o[k], "hide_render", True) for k in ("scarfe0", "scarfe1")]; light("AREA", (.34, -.50, 2.0), 9.5, (1, .60, .26), .43, (.02, -.25, 1.28)).data.shape = "DISK"; light("AREA", (-.9, -.7, 1.7), 1.2, (.5, .68, 1.), .5, (0, -.25, 1.25)); z = 1.265
    O = ribbon("old", [(.115, .16, 2.10), (.110, .02, 1.80), (.100, -.14, 1.50), (.095, -.225, z+.095), (.093, -.255, z+.012), (.093, -.252, z-.085)], .046, knitband("old", .785, .838, L=.95), .003, 1., 3); N_ = ribbon("new", [(-.045, y0+.20, 1.36), (-.060, y0+.29, 1.300), (-.085, -.355, z+.012), (-.093, -.275, z+.020), (-.095, -.232, z-.012), (-.096, -.220, z-.095)], .046, knitband("new", .34, .455, L=.45), .0035, 0., 7)
    def upd(t): n = .0012*math.sin(t*2.4); A.place(0, y0, FLOOR, 180).base(arms=40, spine=10, breath=.4*math.sin(t*2)); A.hold("R", A.local(V(.093, -.262, z-.010+n)), (.45, -.80, .05), (.10, .20, 1), curl=(16, 26, 18), thumb=(26, 10, 10, 12), off=.022); A.hold("L", A.local(V(-.095, -.262, z-.010+n)), (-.45, -.80, .05), (-.10, .20, 1), curl=(16, 26, 18), thumb=(26, 10, 10, 12), off=.022); A.done()
    return dict(dur=D, segs=[(0, 9, 8)], q=(1440, 6), mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH((.0, y0+.02, 1.62), (.0, y0+.07, 1.585), t, D), to=(0, -.235, z+.032), lens=35, dof=(0, -.25, z), fstop=2.8), spp=36, w=1440)
