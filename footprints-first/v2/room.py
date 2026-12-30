"""오두막 안: 문과 시계, 창가 책상(무전기, 녹음기, 기록장, 등), 침대, 난로, 아이 그림."""
from world import *
TX = f"{SP}/a2/tex/"
BACK = CY+.05; DESK = (.86, 2.60, -.80, -.10, FLOOR+.735)                       # x0 x1 y0 y1 상판높이
def pic(name, path, rough=.8, bump=.1, glow=0., tint=(1, 1, 1)):
    def b(n, p):
        t = n.img(path, n.uv()); n.set(p, "Base Color", n.mix(1., t.outputs[0], tint, "MULTIPLY")); n.set(p, "Normal", n.bump(n.noise(300, 3, .6, co=n.obj()), bump, .002))
        if glow: n.set(p, "Emission Color", t.outputs[0]); n.set(p, "Emission Strength", glow)
    return mat(name, rough=rough, build=b, spec=.3)
def sheet(name, c, w, h, m, rot=None, curl=.0, seed=0, n=14, parent=None):
    """살짝 휜 종이"""
    u = np.linspace(-1, 1, n); U, Q = np.meshgrid(u, u); z = curl*(.55*(U*Q)**2+.45*np.clip(np.abs(U)-.5, 0, 1)*np.abs(Q))*w+.0012*fnoise(U*1.3+seed, Q*1.3, 1., 30+seed, 2); i = np.arange(n*n).reshape(n, n); uv = np.stack([(U+1)/2, (Q+1)/2], -1).reshape(-1, 2); return mesh(name, np.stack([U*w/2, Q*h/2, z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), m, c, rot, uv=uv, parent=parent)
def clock(hh, mm, ss=0., c=(0, -.065, FLOOR+2.17), r=.135, sec=True):
    """앞벽에 걸려 방 안(-Y)을 보는 시계"""
    g = obj("clock", None, c, (math.radians(90), 0, 0)); bz = mat("bezel", (.02, .02, .022), .3, .6); lathe("rim", [(r*.99, .0), (r*1.13, .0), (r*1.16, .012), (r*1.15, .034), (r*1.08, .042), (r*1.02, .036), (r*1.0, .02)], bz, parent=g); n = 64; a = np.linspace(0, 2*np.pi, n, endpoint=False); v = np.concatenate([[[0, 0, .012]], np.stack([np.cos(a)*r, np.sin(a)*r, np.full(n, .012)], 1)]); f = np.stack([np.zeros(n, int), 1+np.arange(n), 1+(np.arange(n)+1) % n], 1); mesh("dial", v, f, pic("dialm", TX+"dial.png", .55, 0), uv=v[:, :2]/(2*r)+.5, smooth=False, parent=g)
    hm = mat("hand", (.012, .012, .014), .4)
    def hand(t, L, w, z, back=.18): t = t*2*math.pi; box("h", (math.sin(t)*L*(1-back)/2*r, math.cos(t)*L*(1-back)/2*r, z), (w, L*(1+back)/2*r, .0012), hm, (0, 0, -t), bevel=.0008, parent=g)
    h = hh % 12+mm/60+ss/3600; hand(h/12, .52, .0052, .018); hand((mm+ss/60)/60, .80, .0036, .021)
    if sec: hand(ss/60, .86, .0010, .024, .25)
    lathe("pin", [(.0001, .028), (.006, .027), (.008, .022), (.008, .014)], hm, n=20, parent=g); gl = plane("cgl", (0, 0, .034), r*1.0, r*1.0, glass_mat(refl=.7), parent=g); gl.visible_shadow = False; return g
def radio(c, rz=0., on=True, glow=.9):
    """단파 무전기"""
    g = obj("radio", None, c, (0, 0, rz)); bd = mat("hammer", (.052, .060, .058), .42, .25, build=lambda n, p: n.set(p, "Normal", n.bump(n("ShaderNodeTexVoronoi", {"Vector": n.obj(), "Scale": 190.}).outputs[0], .25, .003))); bk = mat("bak", (.012, .012, .013), .28); ch = mat("chrome", (.5, .5, .5), .22, 1.); W, D, H = .23, .15, .115
    box("bx", (0, 0, H), (W, D, H), bd, bevel=.012, seg=4, parent=g); box("pn", (0, -D-.001, H), (W-.012, .003, H-.012), mat("pnl", (.030, .034, .034), .5), bevel=.002, parent=g); y = -D-.006
    box("dlb", (.055, y, H+.040), (.142, .004, .050), bk, bevel=.003, parent=g); plane("dl", (.055, y-.0048, H+.040), .130, .040, pic("scl", TX+"scale.png", .5, 0, glow=glow if on else 0.), (math.radians(90), 0, 0), parent=g); box("ndl", (.018, y-.0062, H+.040), (.0010, .0006, .039), emat("nd", (1, .18, .05), 1.6), bevel=0, parent=g)
    def knob(x, z, r): lathe("kn", [(r, 0), (r*1.02, .004), (r*.92, .018), (r*.82, .021), (.0001, .021)], bk, (x, y, z), rot=(math.radians(90), 0, 0), n=40, parent=g); lathe("ks", [(r*1.25, 0), (r*1.25, .002), (.0001, .0022)], ch, (x, y+.001, z), rot=(math.radians(90), 0, 0), parent=g); box("km", (x, y-.0215, z+r*.45), (.0009, .0005, r*.35), mat("wht", (.7, .7, .66), .5), bevel=0, parent=g)
    knob(.055, .055, .027); [knob(x, .045, .013) for x in (-.025, .122, .162)]; it = []; cx, cz, R_ = -.128, H+.012, .068
    for k in range(-6, 7): x = k*.0105; h = math.sqrt(max(0, R_*R_-x*x)); it.append((np.array([[cx+x, y-.001, cz-h], [cx+x, y-.001, cz+h]]), np.array([.0022, .0022])))
    tubes("grl", it, ch, 8, parent=g); lathe("spk", [(.0001, 0), (R_*1.04, 0), (R_*1.07, .004), (R_*1.12, .004), (R_*1.12, 0)], bk, (cx, y+.002, cz), rot=(math.radians(90), 0, 0), parent=g); lathe("led", [(.0001, .006), (.004, .004), (.005, 0)], emat("ld", (1, .12, .04) if on else (.03, .005, .004), 6. if on else 1.), (-.205, y, .035), rot=(math.radians(90), 0, 0), n=16, parent=g); [box("ft", (a*.18, b*.11, -.004), (.014, .014, .006), bk, parent=g) for a in (-1, 1) for b in (-1, 1)]; return g
def reel(c, ang, tape, parent, m):
    g = obj("reel", None, c, (0, 0, ang), parent=parent); R_ = .089; al, tp = m
    n = 96; a = np.linspace(0, 2*np.pi, n, endpoint=False); rs = np.array([.012, .024, .030, .050, .074, .082, R_]); hole = lambda k, j: 2 <= k <= 3 and (np.abs(((a[j]+.0) % (2*np.pi/3))-np.pi/3) < .74)
    for z in (.0, .0085): v = np.concatenate([np.stack([r*np.cos(a), r*np.sin(a), np.full(n, z)], 1) for r in rs]); f = [[k*n+j, k*n+(j+1) % n, (k+1)*n+(j+1) % n, (k+1)*n+j] for k in range(len(rs)-1) for j in range(n) if not hole(k, j)]; o = mesh("fl", v, f, al, smooth=False, parent=g); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .0013
    lathe("pack", [(.026, .0015), (tape, .0015), (tape, .0072), (.026, .0072)], tp, n=80, parent=g); lathe("hub", [(.0001, .017), (.006, .017), (.0075, .011), (.013, .010), (.013, -.001)], al, n=36, parent=g); [box("sp", (.0095*math.cos(t), .0095*math.sin(t), .0125), (.0045, .0014, .003), al, (0, 0, t), parent=g, bevel=.0005) for t in (0, 2.094, 4.189)]; return g
def recorder(c, rz=0., a=0., prog=.35, on=True, tilt=0., vu=None):
    """릴 녹음기(위에서 본 데크). a: 릴 회전각"""
    g = obj("rec", None, c, (tilt, 0, rz)); W, D, H = .215, .165, .075; bd = mat("tolex", (.022, .026, .030), .75, build=lambda n, p: n.set(p, "Normal", n.bump(n.noise(420, 3, .7, co=n.obj()), .6, .002))); dk = mat("deck", (.20, .20, .195), .38, .85, build=lambda n, p: n.set(p, "Roughness", n.math("ADD", .28, n.math("MULTIPLY", n.noise(60, 4, .6, co=n.map(n.obj(), (1, .06, 1))), .25)))); al = mat("reelal", (.56, .56, .55), .25, 1.); bk = mat("bak2", (.012, .012, .013), .3); tp = mat("tape", (.060, .030, .018), .28, build=lambda n, p: n.set(p, "Normal", n.bump(n("ShaderNodeTexWave", {"Vector": n.obj(), "Scale": 420.}, wave_type="RINGS", rings_direction="Z").outputs[1], .25, .001)))
    box("cs", (0, 0, H/2), (W, D, H/2), bd, bevel=.008, seg=3, parent=g); box("dck", (0, 0, H+.001), (W-.01, D-.01, .003), dk, bevel=.002, parent=g); [cyl("crn", (sx*(W-.004), sy*(D-.004), .003), (sx*(W-.004), sy*(D-.004), H+.002), .008, al, 14, parent=g) for sx in (-1, 1) for sy in (-1, 1)]; z = H+.012; y = .055; r1, r2 = .030+.050*math.sqrt(1-prog), .030+.050*math.sqrt(prog)
    reel((-.103, y, z), a*.0+a*(.055/r1), r1, g, (al, tp)); reel((.103, y, z), a*(.055/r2)+.7, r2, g, (al, tp)); box("hd", (0, -.077, H+.020), (.052, .020, .016), bk, bevel=.005, seg=3, parent=g); box("hdp", (0, -.098, H+.020), (.030, .001, .008), al, bevel=.0005, parent=g)
    for x in (-.075, .075): cyl("gd", (x, -.052, H), (x, -.052, H+.026), .0042, al, 16, parent=g)
    zt = z+.0045; P = [(-.103-r1*.86, y-r1*.5, zt), (-.0790, -.0475, zt), (-.074, -.0565, zt), (0, -.0560, zt), (.074, -.0565, zt), (.0790, -.0475, zt), (.103+r2*.86, y-r2*.5, zt)]; P = np.array(P); T_ = np.linspace(0, 6, 60); q = np.stack([np.interp(T_, range(7), P[:, k]) for k in range(3)], 1); v = np.concatenate([q-[0, 0, .003], q+[0, 0, .003]]); i = np.arange(59); o = mesh("tp", v, np.stack([i, i+1, i+61, i+60], 1), tp, parent=g, smooth=False); so = o.modifiers.new("t", "SOLIDIFY"); so.thickness = .0003
    for k, x in enumerate((-.150, -.120, -.090, .098, .128, .158)): box("key", (x, -.128, H+.007-(.004 if (k == 2 and on) else 0)), (.0125, .017, .006), mat("ky%d" % k, (.42, .40, .36) if k != 3 else (.22, .20, .19), .4), bevel=.002, parent=g)
    box("vub", (0, -.130, H+.008), (.034, .020, .007), bk, bevel=.002, parent=g); plane("vu", (0, -.130, H+.0155), .030, .016, mat("vuf", (.8, .7, .45), .5, emit=(1, .72, .32, .8 if on else 0.)), parent=g); t = math.radians(vu if vu is not None else -20+30*math.sin(a*2.3)*on); box("vun", (.010*math.sin(t), -.138+.010*math.cos(t), H+.0162), (.0004, .011, .0002), bk, (0, 0, -t), bevel=0, parent=g); return g
def lamp(c, on=1., head=(-.10, -.10, .36), aim=(.0, -.12, 0.), power=11., col=(1, .62, .30)):
    """책상 등. c: 받침 위치"""
    g = obj("lamp", None, c); m = mat("lampg", (.012, .030, .022), .28, .1, coat=.6); br = mat("brass", (.42, .27, .10), .3, 1.); lathe("bs", [(.0001, .022), (.03, .021), (.062, .014), (.070, .006), (.070, 0)], m, parent=g); H_ = V(*head); k = V(H_[0]*.15, H_[1]*.1, .22); t = np.linspace(0, 1, 20)[:, None]; P = (1-t)**2*V(0, 0, .02)+2*t*(1-t)*V(0, 0, .40)+t*t*(H_+V(0, 0, .045)); tubes("neck", [(P, np.full(20, .0052))], br, 12, parent=g)
    d = V(*aim)-V(*c)-H_; q = Vector(d).to_track_quat("-Z", "Y").to_euler(); s = obj("shd", None, H_, q, parent=g); sh = lathe("shade", [(.012, .055), (.024, .052), (.034, .040), (.060, .012), (.082, -.030), (.086, -.042), (.082, -.040), (.056, .010), (.030, .036), (.0001, .046)], m, parent=s); b = sphere("blb", (0, 0, .004), .019, emat("blbm", col, 26.*on+.01), 20, parent=s); b.visible_shadow = False
    if on: w = V(*c)+H_; l = light("SPOT", w, power*on, col, .022, w+d, spot_size=math.radians(148), spot_blend=.55); pl = light("POINT", w+V(0, 0, .09), power*on*.05, col, .05)
    return g
def pencil(a, b, parent=None):
    a, b = V(*a), V(*b); d = (b-a)/np.linalg.norm(b-a); y = mat("pcl", (.50, .30, .03), .35); cyl("pc", a+d*.018, b, .0036, y, 6, parent=parent); cyl("pt", a+d*.004, a+d*.018, .0010, mat("pw", (.55, .38, .22), .7), 12, r2=.0036, parent=parent); cyl("pl", a, a+d*.0045, .0003, mat("ld2", (.03, .03, .033), .4), 8, r2=.0011, parent=parent)
def book(c, rz=0., left="log_l", right="log_blank"):
    """펼친 기록장 (한 쪽 21 x 29cm)"""
    g = obj("book", None, c, (0, 0, rz)); W, H = .205, .285; box("cv", (0, 0, .003), (W+.006, H/2+.005, .003), mat("cover", (.055, .022, .016), .6), bevel=.002, parent=g); n = 22; u = np.linspace(0, 1, n); q = np.linspace(0, 1, 6)
    for sd, tx_ in ((-1, left), (1, right)):
        U, Q = np.meshgrid(u, q); z = .006+.016*np.sin(np.pi*np.clip(U*.92+.02, 0, 1))**.7*(1-U*.55)+.0008*np.sin(U*7+Q*3); X = sd*(U*W+.0006); i = np.arange(6*n).reshape(6, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); f = f if sd > 0 else f[:, ::-1]; uv = np.stack([U if sd > 0 else 1-U, Q], -1).reshape(-1, 2); mesh("pg", np.stack([X, (Q-.5)*H, z], -1).reshape(-1, 3), f, pic("pgm"+tx_, TX+tx_+".png", .85, .12), uv=uv, parent=g)
        for k in range(2): zz = .0042+k*.0009; box("pgs", (sd*W*.5, 0, zz), (W*.5+.0012-k*.0006, H/2+.0004, .0004), mat("pe", (.62, .57, .46), .9), bevel=0, parent=g)
    return g
def ruler(a, b, parent=None):
    a, b = V(*a), V(*b); L = np.linalg.norm(b-a); r = math.atan2(b[1]-a[1], b[0]-a[0]); g = obj("rul", None, (a+b)/2, (0, 0, r), parent=parent); box("rl", (0, 0, 0), (L/2, .016, .0018), wood("rulw", (.30, .18, .06), (.55, .38, .16), .45, 0), bevel=.0008, parent=g); bk = mat("rk", (.02, .02, .02), .6); n = int(round(L*100)); [box("tk", (-L/2+k*.01, .016-.004-(k % 5 == 0)*.002-(k % 10 == 0)*.003, .0019), (.0004, .004+(k % 5 == 0)*.002+(k % 10 == 0)*.003, .0002), bk, bevel=0, parent=g) for k in range(n+1)]; return g
def chair(c, rz=0., m=None):
    g = obj("chair", None, c, (0, 0, rz)); m = m or wood("chw", (.045, .022, .010), (.16, .085, .040), .45, .3); s = .205; h = .45; box("st", (0, 0, h), (s, s, .014), m, bevel=.008, parent=g); [cyl("lg", (a*s*.86, b*s*.86, h), (a*s*1.0, b*s*1.02, 0), .016, m, 14, r2=.012, smooth=True, parent=g) for a in (-1, 1) for b in (-1, 1)]; [cyl("bk", (a*s*.84, s*.90, h), (a*s*.86, s*1.18, h+.46), .014, m, 14, smooth=True, parent=g) for a in (-1, 1)]; [box("sl", (0, s*(.96+.22*t), h+.46*t), (s*.84, .008, .030), m, (math.radians(-9), 0, 0), bevel=.006, parent=g) for t in (.40, .66, .92)]; [cyl("rg", (-s*.95, b*s*.95, .18), (s*.95, b*s*.95, .18), .009, m, 10, smooth=True, parent=g) for b in (-1, 1)]; return g
def bed(x=(CX0+.12, -.62), y=(BACK+.02, BACK+.98)):
    w = wood("bedw", (.035, .018, .010), (.13, .070, .036), .5, .3); x0, x1 = x; y0, y1 = y; z = FLOOR
    for a in (x0, x1): box("hb", (a, (y0+y1)/2, z+(.42 if a == x0 else .30)), (.018, (y1-y0)/2, .20 if a == x0 else .12), w); [box("ps", (a, b, z+(.32 if a == x0 else .22)), (.028, .028, .34 if a == x0 else .24), w) for b in (y0, y1)]
    for b in (y0, y1): box("rl", ((x0+x1)/2, b, z+.27), ((x1-x0)/2, .012, .06), w)
    box("mt", ((x0+x1)/2, (y0+y1)/2, z+.36), ((x1-x0)/2-.02, (y1-y0)/2-.01, .075), mat("mtr", (.42, .40, .35), .9), bevel=.05, seg=5); U, Q = np.meshgrid(np.linspace(0, 1, 90), np.linspace(0, 1, 70)); X = x0+.42+U*(x1-x0-.40); s = (Q-.5)*2; Y = (y0+y1)/2+s*((y1-y0)/2+.02); Z = z+.452+.016*fnoise(U*4, Q*4, 1., 40, 4)+.012*np.sin(U*13+Q*7+3*fnoise(U*3, Q*3, 1., 41, 2)); dr = np.clip((np.abs(s)-.93)/.07, 0, 1); Z -= dr*(.20+.03*np.sin(U*25)); Y += np.sign(s)*dr*.012*np.sin(U*31); i = np.arange(6300).reshape(70, 90)
    def bl(n, p): u = n.uv(); w_ = n.noise(1., 3, .7, co=n.map(u, (260, 260, 1))); st = n("ShaderNodeTexWave", {"Vector": n.map(u, (1, 0, 0)), "Scale": 1.1, "Distortion": 0.}, wave_profile="SIN").outputs[1]; n.set(p, "Base Color", n.mix(n.math("GREATER_THAN", st, .90), (.050, .062, .060), (.20, .18, .14))); n.set(p, "Normal", n.bump(w_, .7, .004))
    mesh("bl", np.stack([X, Y, Z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4), mat("blk", (.06, .07, .07), .95, sheen=.4, build=bl), uv=np.stack([U*3, Q*2], -1).reshape(-1, 2)); sphere("pw", (x0+.24, (y0+y1)/2, z+.475), 1, mat("plw", (.50, .48, .43), .95), 28, scale=(.17, .33, .065))
def stove(c=(-2.05, -.72), glow=1.):
    x, y = c; m = iron("stv", (.020, .020, .022), .55); z = FLOOR; box("sb", (x, y, z+.36), (.21, .25, .22), m, bevel=.02, seg=3); box("sp", (x, y, z+.592), (.235, .275, .012), m, bevel=.006); [box("lg", (x+a*.17, y+b*.20, z+.07), (.018, .018, .08), m) for a in (-1, 1) for b in (-1, 1)]; cyl("pipe", (x, y+.08, z+.6), (x, y+.08, CH), .055, m, 24, smooth=True); cyl("clr", (x, y+.08, z+1.3), (x, y+.08, z+1.34), .061, m, 24); box("dr", (x+.215, y, z+.34), (.008, .13, .11), m, bevel=.004); em = emat("fire", (1, .22, .03), 9.*glow); [box("sl", (x+.2245, y, z+.30+k*.026), (.0008, .085, .0045), em, bevel=0) for k in range(4)]; cyl("kt", (x-.02, y-.06, z+.604), (x-.02, y-.06, z+.72), .085, mat("ket", (.10, .13, .16), .35, .2, coat=.4), 32, r2=.062, smooth=True)
    if glow: light("AREA", (x+.26, y, z+.34), 1.1*glow, (1, .30, .07), (.2, .12), (x+1.5, y, z+.1))
def shelf(c=(1.05, 2.75), z=1.62, seed=3):
    w = wood("shw", (.040, .022, .012), (.13, .075, .040), .55, .4); x0, x1 = c; y = BACK+.03; rng = np.random.default_rng(seed); box("sh", ((x0+x1)/2, y+.11, z), ((x1-x0)/2, .11, .013), w); x = x0+.05
    while x < x1-.12:
        k = rng.random()
        if k < .75:
            for _ in range(rng.integers(3, 8)):
                t = rng.uniform(.010, .024); h = rng.uniform(.085, .125)
                if x+2*t > x1-.05: break
                box("bk", (x+t, y+.10, z+.013+h), (t*.94, rng.uniform(.065, .085), h), mat("bk%d" % rng.integers(1e6), tuple(np.array([.13, .10, .075])*rng.uniform(.25, 1.4)*np.array([1, rng.uniform(.8, 1.1), rng.uniform(.6, 1.3)])), .7), (0, rng.normal(0, .02), 0), bevel=.003); x += 2*t+.001
        else: r = .034; cyl("jar", (x+r, y+.10, z+.013), (x+r, y+.10, z+.14), r, mat("jr", (.10, .08, .06), .25, coat=.5), 24, smooth=True); x += 2*r+.02
        x += rng.uniform(.0, .06)
def lantern(c=(.35, -2.15, 1.98), power=16., col=(1, .56, .24)):
    """들보에 걸린 등유 램프"""
    x, y, z = c; m = iron("lnt", (.05, .05, .05), .4); cyl("ch", (x, y, z+.17), (x, y, CH), .003, m, 8); lathe("top", [(.012, .17), (.03, .165), (.075, .135), (.078, .13), (.04, .125), (.036, .10)], m, (x, y, z)); lathe("bot", [(.036, -.075), (.05, -.08), (.062, -.10), (.062, -.135), (.0001, -.137)], m, (x, y, z)); g = lathe("chim", [(.034, -.075), (.047, -.03), (.044, .02), (.030, .07), (.028, .10)], glass_mat(refl=.5), (x, y, z)); g.visible_shadow = False; fl = lathe("flm", [(.0001, -.055), (.008, -.045), (.010, -.03), (.006, -.008), (.0001, .012)], emat("flmm", (1, .36, .075), 26.), (x, y, z), n=16); fl.visible_shadow = False; fl.visible_glossy = False; l = light("POINT", (x, y, z-.01), power, col, .03); l.visible_glossy = False; return l
def room(pages=("log_l", "log_blank"), time_=(21, 0, 0), dk=1., bolt=1., ang=0., lamp_on=1., stove_on=1., radio_on=True, rec=(0., .35, True), snow=None, glass=True, dirt=.55, old=False, chairpos=((1.62, -1.12, FLOOR), .12), props=True, hang=16., bolt_=None):
    """실내 전체"""
    wl = wood("wall", (.028*dk, .016*dk, .010*dk), (.125*dk, .070*dk, .038*dk), .6, .35); fl = wood("floor", (.030*dk, .018*dk, .012*dk), (.13*dk, .080*dk, .048*dk), .48, .55); ir = iron(); D0, D1, DH = DOOR
    planks("floor", (CX0, CY, FLOOR-.02), (1, 0, 0), (0, 1, 0), CX1-CX0, -CY+.02, fl, .145, .02, .004, 21, cham=.003); planks("ceil", (CX0, 0, CH+.02), (1, 0, 0), (0, -1, 0), CX1-CX0, -CY, wl, .18, .02, .004, 22); [box("beam", (x, CY/2, CH-.07), (.06, -CY/2, .075), wl, bevel=.008) for x in (-1.5, .0+.95, 2.3)]
    planks("bwall", (CX0, BACK, FLOOR), (1, 0, 0), (0, 0, 1), CX1-CX0, CH-FLOOR, wl, .17, .022, .004, 23).rotation_euler = (0, 0, 0); hol = [(CX1-D1-.07, CX1-D0+.07, 0, DH-FLOOR+.03), (CX1-WIN[1], CX1-WIN[0], WIN[2]-FLOOR, WIN[3]-FLOOR)]; planks("fwall", (CX1, -.045, FLOOR), (-1, 0, 0), (0, 0, 1), CX1-CX0, CH-FLOOR, wl, .17, .022, .004, 24, hol)
    planks("lwall", (CX0, 0, FLOOR), (0, -1, 0), (0, 0, 1), -CY, CH-FLOOR, wl, .17, .022, .004, 25); planks("rwall", (CX1, CY, FLOOR), (0, 1, 0), (0, 0, 1), -CY, CH-FLOOR, wl, .17, .022, .004, 26)
    ins = mat("ins", (.010, .007, .005), .95); q = .010; yb = -.030                                # 틈으로 빛이 새지 않게 막는 속벽
    def fb(a, b, c, d): box("ins", ((a+b)/2, yb, (c+d)/2), ((b-a)/2, q, (d-c)/2), ins, bevel=0)
    fb(CX0, D0-.05, -.2, CH+.1); fb(D0-.05, D1+.05, DH+.02, CH+.1); fb(D1+.05, WIN[0], -.2, CH+.1); fb(WIN[1], CX1, -.2, CH+.1); fb(WIN[0], WIN[1], -.2, WIN[2]); fb(WIN[0], WIN[1], WIN[3], CH+.1); mx, my = (CX0+CX1)/2, CY/2
    box("ins", (mx, CY-.02, 1.2), ((CX1-CX0)/2+.1, q, 1.5), ins, bevel=0); [box("ins", (x, my, 1.2), (q, -CY/2+.1, 1.5), ins, bevel=0) for x in (CX0-.03, CX1+.03)]; box("ins", (mx, my, CH+.06), ((CX1-CX0)/2+.1, -CY/2+.1, q), ins, bevel=0); box("ins", (mx, my-.03, FLOOR-.05), ((CX1-CX0)/2+.1, -CY/2, q), ins, bevel=0)
    for x in (D0-.055, D1+.055): box("cas", (x, -.075, (FLOOR+DH-.022)/2), (.05, .014, (DH-.022-FLOOR)/2), wl); box("jmb", (x+(.03 if x < 0 else -.03), .0, FLOOR+DH/2-.05), (.022, .075, DH/2), wl)
    box("casT", (0, -.077, DH+.035), (.56, .015, .055), wl); dr = door(ang, wl, ir, bolt); box("keep", (D1+.055, -.115, FLOOR+1.02), (.030, .020, .024), ir); window(wl, glass_mat(dirt=dirt) if glass else None)
    x0, x1, y0, y1, z = DESK; dw = wood("deskw", (.030, .015, .008), (.15, .078, .036), .36, .35); planks("dtop", (x0, y0, z-.03), (1, 0, 0), (0, 1, 0), x1-x0, y1-y0, dw, .175, .03, .002, 27, lens=(5, 6)); box("apr", ((x0+x1)/2, y0+.05, z-.09), ((x1-x0)/2-.04, .010, .055), dw); [box("dlg", (x, y, FLOOR+(z-FLOOR-.03)/2), (.028, .028, (z-FLOOR-.03)/2), dw) for x in (x0+.06, x1-.06) for y in (y0+.06, y1-.05)]
    clock(*time_)
    if hang: lantern(power=hang)
    if not props: return dr
    radio((1.12, -.36, z+.010), .16, radio_on); recorder((2.30, -.40, z+.001), -.10, *rec); lamp((2.505, -.150, z), lamp_on); book((1.62, -.55, z+.001), .03, *pages); pencil((1.735, -.62, z+.028), (1.845, -.50, z+.010)); lathe("mug", [(.0001, .004), (.036, .004), (.038, .010), (.039, .088), (.0365, .090), (.035, .084), (.034, .012)], mat("mug", (.30, .30, .28), .25, coat=.5), (1.40, -.27, z)); chair(*chairpos)
    bed(); stove(glow=stove_on); shelf(); dm = pic("drw", TX+"drawing.png", .9, .15); sheet("draw", (.62, BACK+.0265, FLOOR+1.42), .30, .417, dm, (math.radians(90), 0, 0), .02); [sphere("pin", (.62+a*.13, BACK+.032, FLOOR+1.42+.19), .0048, mat("pinm", (.5, .4, .12), .3, 1.), 12) for a in (-1, 1)]
    sheet("map", (-1.45, BACK+.027, FLOOR+1.55), .86, .645, pic("mapm", TX+"map.png", .85, .1), (math.radians(90), 0, 0), .01); box("baro", (-.62, -.075, FLOOR+1.55), (.085, .020, .19), dw, bevel=.01); lathe("bard", [(.0001, .006), (.055, .006), (.062, .012), (.066, .004), (.066, 0)], mat("brs", (.40, .27, .11), .3, 1.), (-.62, -.095, FLOOR+1.60), rot=(math.radians(90), 0, 0)); [cyl("hk", (-1.0-.16*k, -.07, FLOOR+1.58), (-1.0-.16*k, -.13, FLOOR+1.60), .006, ir, 10) for k in range(3)]; return dr
