"""1막: 발견. 문 앞의 한 쌍, 들어온 적 없는 발자국."""
from room import *
from act import *
def day(st=1.1, el=16, az=-62, amb=1., sun=(1, .90, .80), sky=(.16, .19, .235), soft=7):
    """낮게 깔린 겨울 해. az: 해가 있는 방위(0=+Y, -90=왼쪽)"""
    world(sky, amb); a, e = math.radians(az), math.radians(el); d = V(math.sin(a)*math.cos(e), math.cos(a)*math.cos(e), math.sin(e)); o = light("SUN", (0, 0, 9), st, sun, math.radians(soft)); o.rotation_euler = Vector(-d).to_track_quat("-Z", "Y").to_euler(); return d
def her_boots(n0=0, n1=109, back=True):
    """깃발을 꽂으러 오간 그녀의 발자국 (깃발 바깥쪽)"""
    o = []; rng = np.random.default_rng(12)
    for k in range(n0, n1): y = 1.7+k*.63; sd = 1 if k % 2 else -1; o.append((1.86+sd*.10+.10*math.sin(y*.21)+rng.normal(0, .015), y, rng.normal(0, 4)-sd*4, sd)); back and o.append((2.40+sd*.10+.12*math.sin(y*.17+1)+rng.normal(0, .015), y+.3, 180+rng.normal(0, 4)+sd*4, -sd))
    return o
DAYHZ = ((.115, .138, .172), 26, 110, .62)
PUSH = lambda a, b, t, d: tuple(np.asarray(a, float)+(np.asarray(b, float)-np.asarray(a, float))*(lambda x: x+.0*x)(t/d))
def S01():
    """문이 열리면, 발자국 한 쌍이 이쪽을 보고 서 있다"""
    sn = snow_mat(True); Field(range(1, 41)).build(sn, fine=[(-1.1, 1.1, .20, 3.2, .0065)]); surround(700, hi=True); day(1.25, 13, -34); dr = room(props=False, hang=0, ang=0, bolt=1., time_=(14, 6, 0), dirt=.4); light("AREA", (-1.25, -2.0, .75), 6.5, (1, .46, .20), .5, (.10, -.05, 1.05)); light("AREA", (1.1, -2.6, 1.9), 4.2, (.62, .76, 1.), 1.0, (.05, -.05, 1.2))       # 난로와 창에서 번진 빛: 문과 빗장이 어렴풋이 보임
    def upd(t): set_door(dr, 100*sm(3.3, 4.75, t)-3*sm(4.75, 5.4, t), 1-sm(2.05, 2.4, t))
    D = 10.4; return dict(dur=D, mode="mix", upd=upd, anim=[(48, 60), (78, 132)], hold=[(0, 48), (60, 78)], cam=lambda t: dict(loc=PUSH((.02, -1.62, 1.46), (.01, -1.50, 1.44), max(0, t-5.5), D-5.5), to=(0, .40, .86), lens=21.5, dof=2.9, fstop=5.6), spp=56, w=1600, fx=lambda t: dict(haze=DAYHZ))
def S02():
    """발자국과 그녀의 발이 문턱에서 마주 본다"""
    sn = snow_mat(True); Field(range(1, 9)).build(sn, fine=[(-.75, .95, .30, 2.6, .0045)], ys=(0, 16), far=False); cabin_out(98, snow=sn); day(1.5, 13, -58); A = Actor("hood", hide_head=True); A.place(.02, -.10, FLOOR+.005, 180).base(arms=40, head=(0, 20, 0)).done(); D = 6.2
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.66, 2.62, .36), (.52, 2.38, .33), t, D), to=(-.03, .60, .10), lens=31, dof=(-.10, .95, 0), fstop=2.2), step=24, spp=64)
def S03():
    """그녀 뒤에서: 숲까지 곧게 이어진 한 줄"""
    sn = snow_mat(); Field(range(1, 41), boots=[(-.62, 1.15, 172, 1), (-.86, 1.62, 5, -1)]).build(sn, fine=[(-1.6, 1.6, .3, 5.5, .009)]); surround(900, hi=True); day(1.3, 12, -50); screen_box((-5.2, 9.5)); A = Actor("hood"); A.place(-.80, 1.95, -.03, 183).base(arms=41, head=(-6, 3, 0)).done(); D = 11.6
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.30, -.62, 1.66), (.18, .42, 1.60), t, D), to=PUSH((.10, 9, .62), (.0, 14, 1.05), t, D), lens=25), step=16, spp=40, fx=lambda t: dict(haze=DAYHZ, breath=[dict(p=(-.80, 2.22, 1.30), puffs=(.6, 3.4, 6.3, 9.1), size=.34, dr=(.35, -.30), col=(.20, .22, .25), k=.30)]))
def S04():
    """수직으로 내려다본 흰 들판. 꿰맨 자국 같은 한 줄"""
    sn = snow_mat(); Field(range(1, 41), drift=1.6, boots=[(-.62, 1.15, 172, 1)]).build(sn, strip=.03); surround(1000); day(1.7, 9, -74, amb=.75); cabin_out(98, snow=sn); lamp_pole(on=False); screen_box((-5.2, 9.5)); A = Actor("hood"); A.place(-.80, 1.95, -.03, 183).base(arms=41).done(); D = 6.6
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((.8, 34, 78), (.8, 35.2, 72), t, D), to=PUSH((.8, 34, 0), (.8, 35.2, 0), t, D), lens=34, roll=90), step=40, spp=40)
def s05l(t):
    """손전등 위치와 겨누는 곳"""
    k = sm(2.3, 3.7, t); w = sm(0, 1.5, t); x = lerp(-.62, -1.10, w); y = lerp(-.95, -1.92, w); yaw = lerp(-28, -10, w); g = V(.10, -.36-.14*k, 1.02-.90*k); p = V(x, y, FLOOR)+yawm(yaw)@g; tg = V(lerp(.6, -1.0, sm(.2, 2.2, t)), lerp(-2.2, -2.75, sm(.2, 2.2, t)), FLOOR); return p, lerp(tg, V(-1.46, -3.62, FLOOR+.115), sm(2.4, 3.9, t))
def S05():
    """침대 밑에서 본 방. 손전등 빛이 이쪽을 찾는다"""
    room(hang=0, lamp_on=0, stove_on=.35, radio_on=False, rec=(0, .35, False), time_=(14, 12, 0)); day(1.6, 14, -30, amb=1.6); A = Actor("hood"); D = 5.4; fl = light("SPOT", (0, 0, 1), 120, (1, .86, .62), .018, spot_size=math.radians(34), spot_blend=.45); bl = sphere("lens", (0, 0, 0), .020, emat("fl", (1, .88, .66), 60.), 16); bl.visible_shadow = False
    def upd(t):
        k = sm(2.3, 3.7, t); w = sm(0, 1.5, t); x = lerp(-.62, -1.10, w); y = lerp(-.95, -1.92, w); yaw = lerp(-28, -10, w); A.place(x, y, FLOOR, yaw); ph = .15+w*1.0
        if w < 1: A.walk(ph, .5)
        else: A.base(arms=38, spine=8+52*k, head=(0, 30*k, 0), move=(0, 0, -.47*k)).feet((0, -.16*k, .0, 0), (0, .20*k, .05*k, 48*k), (0, -1, .1))
        g = V(.10, -.36-.14*k, 1.02-.90*k); A.reach("R", A.local(A.world(g*[-1, 1, 1]-V(0, 0, A.fz))), (-1, .5, -.4)); A.done(); p = V(x, y, FLOOR)+yawm(yaw)@g; tg = V(lerp(.6, -1.0, sm(.2, 2.2, t)), lerp(-2.2, -2.75, sm(.2, 2.2, t)), FLOOR); tg = lerp(tg, V(-1.46, -3.62, FLOOR+.115), sm(2.4, 3.9, t)); q = tg-p; fl.location = p; bl.location = p-.012*q/np.linalg.norm(q); fl.rotation_euler = Vector(q).to_track_quat("-Z", "Y").to_euler()
    return dict(dur=D, mode="anim", step=2, upd=upd, cam=lambda t: dict(loc=(-1.47, -3.62, FLOOR+.105), to=(-1.10, -1.90, FLOOR+.205), lens=26, dof=1.75, fstop=4), spp=28, w=1280, fx=lambda t: dict(beam=[dict(P=s05l(t)[0], A=s05l(t)[1]-s05l(t)[0], inner=9, outer=17, k=.010, col=(1, .86, .62), far=8.)]))
def S06():
    """눈 덮인 고갯마루의 작은 오두막"""
    sn = snow_mat(); Field(range(1, 41), boots=[]).build(sn); surround(1100, seed=0, hi=True); day(.55, 8, -78, amb=.62, sky=(.11, .145, .21)); cabin_out(0, snow=sn); lamp_pole(); screen_box((-5.2, 9.5)); light("AREA", (1.7, .06, 1.42), 16, (1, .60, .26), (1.1, .9), (1.7, 3, .6)); plane("wglow", (1.7, -.10, 1.42), .58, .48, emat("wg", (1, .55, .22), 1.8), (math.radians(90), 0, 0)); m = iron(); cyl("mast", (-2.2, -2.0, 2.4), (-2.2, -2.0, 7.2), .022, m, 10); D = 10.8
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((-17, 33, 9.5), (-15.4, 30.5, 8.9), t, D), to=(1.5, 5.5, 1.6), lens=33), step=30, spp=40, fx=lambda t: dict(haze=((.062, .082, .120), 34, 90, .6)))
def S07():
    """재는 사람"""
    sn = snow_mat(True); Field(range(1, 5)).build(sn, fine=[(-.55, .75, .35, 1.75, .0035)], ys=(0, 8), far=False); day(1.5, 14, -40); ruler((.415, 1.255, .012), (.415, .655, .012)); A = Actor("hood", hide_head=True, gloves=False); D = 4.4; rg = mat("glove", (.030, .026, .024), .75, spec=.3, build=lambda n, p: n.set(p, "Normal", n.bump(n.noise(240, 4, .7, co=n.obj()), .5, .002)))
    A.P.parts["body"][2].data.materials[0] = rg; A.place(.98, 1.02, -.62, 90).base(arms=30, spine=40, fing=30); A.reach("R", A.local(V(.52, 1.12, .085)), (0, .5, 1), mh.rot((0, 0, 1), 18)@mh.rot((0, 1, 0), 52)@mh.rot((1, 0, 0), 10)); A.done()
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((-.42, 1.62, .78), (-.36, 1.55, .72), t, D), to=(.20, .97, .0), lens=34, dof=(.17, .98, 0), fstop=2.8), step=36, spp=64)
def S07b():
    """기록장"""
    room(props=True, hang=10, lamp_on=1., pages=("log_l", "log_blank"), time_=(14, 41, 0)); day(.6, 14, -60, amb=.3); D = 5.8; z = DESK[4]
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((1.50, -.86, z+.40), (1.505, -.80, z+.34), t, D), to=(1.535, -.545, z), lens=40, dof=(1.53, -.55, z+.012), fstop=2.8), step=36, spp=64)
def S08():
    """붉은 깃발의 줄을 따라 앞으로"""
    sn = snow_mat(); Field(range(1, 41), boots=her_boots()).build(sn, fine=[(-.8, 2.4, 2.2, 13, .012)]); surround(900, hi=True); day(1.0, 9, -74, amb=.8, sky=(.13, .165, .225)); fm = flag_mats(); [flag(i, fm, wave=.25, t=i*.7) for i in range(1, 41)]; D = 7.0
    return dict(dur=D, cam=lambda t: dict(loc=PUSH((-.62, 2.6, .92), (-.50, 5.6, .98), t, D), to=PUSH((.62, 13, .55), (.35, 20, .72), t, D), lens=27, dof=6., fstop=4), step=6, more=(74, 76, 80, 82, 86, 88), spp=32, fx=lambda t: dict(haze=((.092, .118, .162), 26, 110, .62)))
def S09():
    """숲 안쪽에서 그녀를 본다"""
    sn = snow_mat(); F = Field(range(26, 41), boots=her_boots(78, 109)).build(sn, ys=(40, 80.)); dk = tree_mats(.8); surround(800, seed=0, hi=True, avoid=[(.1, y_, 2.2) for y_ in range(79, 89, 2)]+[(-2.2, 78.4, 1.6), (1.95, 77.6, 1.6), (3.0, 76.4, 3.0), (-3.9, 80.6, 1.8), (3.3, 80.2, 1.8)]); rng = np.random.default_rng(5); bk = dk[0]
    it = []
    for x, y, r in ((-2.15, 78.4, .20), (1.95, 77.6, .15), (-.95, 81.0, .085), (3.3, 80.2, .22), (-3.9, 80.6, .24), (.62, 83.3, .05), (1.55, 82.2, .10)): z = np.linspace(-.3, 7, 26); it.append((np.stack([x+.03*np.sin(z*1.1+x), y+.03*np.sin(z*.9), z], 1), r*(1-z*.035)*(1+.35*np.exp(-np.clip(z, 0, 9)*4))))
    tubes("trunks", it, bk, 20); br = []
    for x, y, r in ((-2.15, 78.4, .2), (1.95, 77.6, .15), (3.3, 80.2, .22), (-3.9, 80.6, .24), (-.95, 81.0, .08)):
        for k in range(16): a = rng.uniform(0, 6.28); z = rng.uniform(.5, 5.5); L = rng.uniform(.25, 1.1); s = np.linspace(0, 1, 8); br.append((np.stack([x+np.cos(a)*(r+s*L), y+np.sin(a)*(r+s*L), z+s*L*rng.uniform(-.5, .1)+.05*np.sin(s*7+k)], 1), .012*(1-s*.8)))
    tubes("twigs", br, bk, 5); day(1.0, 9, -74, amb=.8, sky=(.13, .165, .225)); fm = flag_mats(); [flag(i, fm) for i in range(28, 41)]; A = Actor("hood", mh.face(open_=.4, inner=.5)); D = 8.0
    def upd(t):
        k = sm(5.05, 5.35, t); q = sm(5.5, 6.7, t); H = (7*sm(1.2, 2.6, t)-4*k, 2-5*k, 0)
        if 0 < q < 1: A.place(1.95, 70.1-.50*q, -.03, 184).walk(.62-.5*q, .5*min(1, q*5, (1-q)*5), arms=40, head=H)
        else: A.place(1.95, 70.1-.50*q, -.03, 184).base(arms=40, head=H, breath=.6*math.sin(t*2.)).feet((-.055, 0, 0, 0), (.055, .03, 0, 0))
        A.done()
    return dict(dur=D, mode="anim", step=3, upd=upd, cam=lambda t: dict(loc=PUSH((.10, 85.6, 1.55), (.08, 85.0, 1.55), t, D), to=(-.10, 70, 1.12), lens=50, dof=15.5, fstop=1.6), spp=24, w=1280, fx=lambda t: dict(near=((14.2, 4.5), (9., 8.)), haze=((.092, .118, .162), 40, 110, .55), breath=[dict(p=(1.95, 70.3, 1.27), puffs=(.5, 2.9, 4.6, 5.5, 6.4, 7.3), size=.26, dr=(.42, -.10), col=(.12, .14, .18), k=.30)]))
