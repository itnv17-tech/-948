"""SDF 등장 요소: 도은(어른/일곱 살), '그것'(설피를 신은 관측 기계), 관측소, 실내 소품."""
import math
import numpy as np
from engine import F, NP_, lamp

# ---------------------------------------------------------------- materials
M = {n: i for i, n in enumerate("coat skin scarf boot pants fur eye hair mitt pack paint metal brass dish glass corona wood snow wall roof window door conc iwood radio dial paper shade torch tglass amberw bark needle floor iwall cloth red black mirror lip".split())}
MA = np.zeros((48, 3), F); MS = np.zeros((48, 4), F); ME0 = np.zeros((48, 3), F)
def mat(n, alb, spec=0., gloss=20., pat=0, snow=0., em=(0, 0, 0)):
    i = M[n]; MA[i] = alb; MS[i] = (spec, gloss, pat, snow); ME0[i] = em
mat("coat", (.075, .105, .20), .05, 12, 4); mat("skin", (.80, .56, .44), .06, 14, 10); mat("scarf", (.62, .045, .035), 0, 1, 2)
mat("boot", (.05, .042, .04), .20, 30); mat("pants", (.055, .06, .085), 0, 1, 4); mat("fur", (.62, .55, .46), 0, 1, 7)
mat("eye", (.008, .008, .010), 1.2, 160); mat("hair", (.035, .024, .020), .16, 26, 8); mat("mitt", (.34, .33, .34), 0, 1, 2)
mat("pack", (.20, .19, .12), .03, 10, 4)
mat("paint", (.60, .66, .62), .10, 26, 9, .9, (2.6, 1.15, .32)); mat("metal", (.085, .09, .10), .55, 34, 0, .35)
mat("brass", (.46, .29, .11), .9, 40, 0, .3); mat("dish", (.035, .038, .045), .45, 26, 3, .5)
mat("glass", (.1, .08, .05), 0, 1, 5, 0, (3.3, 1.95, .74)); mat("corona", (.1, .05, .02), 0, 1, 0, 0, (4.2, 2.0, .55))
mat("wood", (.30, .19, .10), .08, 16, 8, .35); mat("snow", (.80, .85, .93), 0, 1)
mat("wall", (.17, .235, .25), .03, 10, 1, .3); mat("roof", (.10, .055, .05), .05, 10, 1, 1.); mat("window", (.02, .02, .02), 0, 1, 6, 0, (2.3, 1.25, .45))
mat("door", (.30, .12, .07), .05, 14, 1); mat("conc", (.30, .30, .31), 0, 1, 0, 1.); mat("iwood", (.27, .165, .09), .10, 18, 8)
mat("radio", (.17, .20, .17), .25, 24, 3); mat("dial", (.02, .02, .02), 0, 1, 11, 0, (1.9, 1.25, .55)); mat("paper", (.72, .66, .54), 0, 1)
mat("shade", (.10, .20, .16), .35, 30); mat("torch", (.12, .12, .13), .5, 30); mat("tglass", (.1, .1, .1), 0, 1, 0, 0, (10, 9.4, 8.))
mat("amberw", (.1, .1, .1), 0, 1, 0, 0, (1.5, .78, .26)); mat("bark", (.10, .07, .05), 0, 1, 8); mat("needle", (.045, .085, .065), 0, 1)
mat("floor", (.16, .10, .06), .10, 18, 1); mat("iwall", (.30, .27, .20), 0, 1, 1); mat("cloth", (.24, .20, .17), 0, 1, 2)
mat("lip", (.42, .13, .11), 0, 1); mat("red", (.55, .05, .04), .2, 30); mat("black", (.012, .012, .014), .3, 30); mat("mirror", (.02, .03, .05), .6, 60)
def mats(**em):
    """발광 세기를 프레임마다 바꾼다: glass=0.3 처럼 배율."""
    ME = ME0.copy()
    for k, v in em.items(): ME[M[k]] = ME0[M[k]]*v if np.isscalar(v) else v
    return MA, MS, ME
AMBER = (1.0, .52, .17)

# ---------------------------------------------------------------- primitives
def V(*a): return np.array(a, float)
def nrm(v): v = np.array(v, float); return v/(np.linalg.norm(v)+1e-12)
def frame_z(z, up=(0, 1, 0)):
    z = nrm(z); up = np.array(up, float)
    if abs(z@up) > .98: up = V(0, 0, 1)
    x = nrm(np.cross(up, z)); return np.array([x, np.cross(z, x), z])
def frame_y(y, ref=(0, 0, 1)):
    y = nrm(y); ref = np.array(ref, float)
    if abs(y@ref) > .98: ref = V(1, 0, 0)
    x = nrm(np.cross(y, ref)); return np.array([x, y, np.cross(x, y)])
def yawR(t, pitch=0., roll=0.):
    s, c = math.sin(t), math.cos(t); R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]], float)
    if pitch: s, c = math.sin(pitch), math.cos(pitch); R = np.array([[1, 0, 0], [0, c, s], [0, -s, c]])@R
    if roll: s, c = math.sin(roll), math.cos(roll); R = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])@R
    return R
I3 = np.eye(3)

class Prims:
    def __init__(s): s.r = []; s.g = 0
    def new(s): s.g += 1; return s
    def _add(s, ty, mat, k, c, d, ra, rb, x, R, op, bc, br, aux=0.):
        s.r.append([ty, M[mat], k, *c, *d, ra, rb, x, *np.asarray(R).ravel(), s.g, op, *bc, br+k+.01, aux]); return s
    def cap(s, a, b, ra, rb, m, k=.02, op=0):
        a = np.asarray(a, float); b = np.asarray(b, float); d = b-a; l2 = d@d+1e-9
        return s._add(0, m, k, a, d, ra, rb, 1/l2, I3, op, (a+b)/2, math.sqrt(l2)/2+max(ra, rb))
    def sph(s, c, r, m, k=.0, op=0): return s.cap(c, np.asarray(c, float)+V(0, 1e-4, 0), r, r, m, k, op)
    def box(s, c, h, R, m, r=.012, k=0., op=0, ty=1, aux=0.): return s._add(ty, m, k, c, h, 0, 0, r, R, op, c, float(np.linalg.norm(h)), aux)
    def cyl(s, c, ax, rad, hh, m, r=.008, k=0., op=0, R=None): return s._add(2, m, k, c, (0, 0, 0), rad, hh, r, frame_z(ax) if R is None else R, op, c, math.hypot(rad, hh))
    def tor(s, c, R, rad, tube, m, e=0., k=0., op=0): return s._add(3, m, k, c, (0, 0, e), rad, tube, 0, R, op, c, rad+tube+e)
    def ell(s, c, h, R, m, k=0., op=0, aux=0.): return s._add(4, m, k, c, h, 0, 0, 0, R, op, c, max(h), aux)
    def cup(s, c, open_dir, rad, th, m): return s._add(6, m, 0, c, (0, 0, 0), rad, th, 0, frame_z(open_dir), 0, c, rad+th)
    def cone(s, c, ax, hh, ra, rb, m, k=0., op=0): return s._add(7, m, k, c, (0, hh, 0), ra, rb, 0, frame_y(ax), op, c, math.hypot(max(ra, rb), hh))
    def arr(s): return np.array(s.r, np.float64).reshape(-1, NP_)
    def __iadd__(s, o):
        for r in o.r: r = list(r); r[21] += s.g+1; s.r.append(r)
        s.g += o.g+1; return s

def ik(h, f, l1, l2, bend):
    d = f-h; L = np.linalg.norm(d); L2 = min(L, (l1+l2)*.9995); d = d/(L+1e-9)
    if L > L2: f = h+d*L2
    a = (l1*l1-l2*l2+L2*L2)/(2*L2); q = math.sqrt(max(0, l1*l1-a*a))
    b = np.asarray(bend, float); b = nrm(b-d*(b@d)); return h+d*a+b*q, f
def sm(a, b, x): t = min(1., max(0., (x-a)/(b-a))); return t*t*(3-2*t)

def gait(s, L, j, st=.62):
    """진행거리 s, 보폭 L(한 발짝), 발 j. 반환 (발 위치 s좌표, 들림 0..1, 디딘 발자국 번호 or None, 스윙비율)"""
    u = (s/L-j)/2+st/2; n = math.floor(u); fr = u-n; p0 = (2*n+j)*L
    if fr < st: return p0, 0., 2*n+j, 0.
    q = (fr-st)/(1-st); e = q*q*(3-2*q); return p0+2*L*e, math.sin(math.pi*q), None, q

# ---------------------------------------------------------------- 도은
def human(pos, yaw, s=0., step=.62, amp=1., child=False, lean=0., run=False, head=(0., 0.), arms=None, t=0., wind=(0., 0.), hood=True, blink=0., feet=None,
          crouch=0., detail=False, ground=None, breathe=0., torch=None, look_down=0., scarf=True, turn=0., coat="coat", smile=0., footx=None, st=None):
    """pos=지면 위치, yaw=바라보는 방향, s=누적 이동거리(걸음 위상). 반환 Prims, info"""
    P = Prims(); k = .66 if child else 1.; hk = 1.42 if child else 1.13
    R = yawR(yaw); rt, up, fw = R; pos = np.asarray(pos, float)
    bob = 0.
    if amp > 0 and feet is None: bob = (.030 if run else .016)*k*amp*math.cos(2*math.pi*s/step*1.0+.3)
    hipy = (.86 if not child else .56)-crouch*(.40 if not child else .22)+bob
    hip = pos+up*hipy
    Rb = yawR(yaw+turn, lean); bu = Rb[1]; bf = Rb[2]; br = Rb[0]
    ch = hip+bu*(.44*k); nk = hip+bu*(.55*k); hd = nk+bu*(.145*k*(1.06 if child else 1))+bf*.015*k+up*(.012 if child else 0)
    Rh = yawR(yaw+turn+head[0], lean*.35+head[1]); hr, hu, hf = Rh
    # 다리
    for j, sg in ((0, -1), (1, 1)):
        h = hip+rt*sg*.088*k-up*.02
        if feet is not None:
            f = np.asarray(feet[j][0], float); lift = feet[j][1]; ft = nrm(fw+up*(-.5*lift)) if len(feet[j]) < 3 else nrm(feet[j][2])
        elif amp <= 0: f = pos+rt*sg*.10*k+fw*(.02*sg)*k; lift = 0; ft = fw
        else:
            p, lf, _, q = gait(s, step, j, st or (.40 if run else .60))
            lift = lf; f = pos+fw*(p-s)+rt*sg*(footx or .075*k)+up*lf*(.26 if run else .11)*k
            ft = nrm(fw+up*(-.9*lf if q < .55 else .25*lf)*(1.2 if run else .7))
        if ground is not None and feet is None: f = f+up*(ground(f[0], f[2])-pos[1])
        an = f+up*.095*k-ft*.02*k
        l1 = l2 = (.402 if not child else .268)
        kn, an = ik(h, an, l1, l2, fw)
        P.cap(h, kn, .092*k*1.05, .070*k*1.1, "pants", .03).cap(kn, an, .070*k*1.1, .058*k*1.1, "pants", .02)
        P.new(); P.cap(kn*.35+an*.65, an, .074*k*1.1, .062*k*1.1, "boot", .02).cap(an-ft*.045*k-up*.035*k, an+ft*.135*k-up*.045*k, .055*k*1.1, .052*k*1.1, "boot", .03)
        P.new()
    # 외투
    sw = .035*math.sin(math.pi*s/step)*amp
    P.cone(hip-bu*.05*k+br*sw*.6, bu+br*sw, .20*k, .232*k, .165*k, coat, .0).cap(hip+bu*.10*k, ch-bu*.02*k, .160*k, .138*k*(1+breathe), coat, .06)
    P.cap(ch+br*.115*k, ch-br*.115*k, .098*k, .098*k, coat, .06)
    # 팔
    hands = []; mt = []
    for j, sg in ((0, -1), (1, 1)):
        sh = ch+br*sg*.185*k+bu*.02*k
        if arms is not None and arms[j] is not None: tgt = np.asarray(arms[j], float); bend = -bu*.8+br*sg*.5-bf*.2
        else:
            a = math.cos(math.pi*(s/step-j)+math.pi)*amp*(.95 if run else .42)
            if run: tgt = sh+bf*(.17+.20*a)*k-bu*(.20-.10*a)*k-br*sg*.02*k; bend = -bf-bu*.4
            else: tgt = sh-bu*(.46-.03*abs(a))*k+bf*(.05+.22*a)*k+br*sg*.055*k; bend = -bf+br*sg*.2
        el, wr = ik(sh, tgt, .245*k, .235*k, bend)
        P.cap(sh, el, .074*k, .062*k, coat, .035).cap(el, wr, .064*k, .060*k, coat, .015)
        dr = nrm(wr-el); mt.append(((wr-dr*.01, wr+dr*.075*k, .044*k, .046*k, "mitt", .02), (wr+dr*.02*k, wr+dr*.05*k-br*sg*.05*k+up*.02*k, .02*k, .022*k, "mitt", .02)))
        hands.append((wr+dr*.06*k, dr))
    P.new()
    for a_, b_ in mt: P.cap(*a_).cap(*b_); P.new()
    for q in range(4):      # 떡볶이 단추
        yy = .36-.13*q; o = hip+bu*yy*k; rad = (.150 if yy > .1 else .165+(.1-yy)*.17)*k; o = o+bf*(rad+.006*k); P.cap(o-br*.022*k, o+br*.022*k, .0085*k, .0085*k, "wood", 0)
    P.new()
    # 머리
    c = hd+hu*.105*k*hk; q = k*hk
    if hood:
        P.sph(c-hf*.020*q+hu*.012*q, .158*q, coat, .02).cap(c-hf*.055*q-hu*.05*q, nk-bf*.02, .118*q, .105*q, coat, .05)
        P.ell(c+hf*.135*q-hu*.012*q, (.098*q, .118*q, .135*q), Rh, coat, .02, 1)
        P.new(); P.tor(c+hf*.092*q-hu*.010*q, np.array([hr, hf, hu]), .100*q, .030*q, "fur", .016*q, .0); P.new()
    else:
        P.ell(c+hu*.012*q-hf*.018*q, (.132*q, .134*q, .128*q), Rh, "hair", .0).cap(c-hf*.05*q-hu*.02*q, c-hf*.062*q-hu*.125*q, .098*q, .080*q, "hair", .05)
        P.ell(c+hf*.115*q-hu*.045*q, (.100*q, .108*q, .110*q), Rh, "hair", .015*q, 1); P.new()
    P.ell(c+hu*.002, (.108*q, .118*q, .110*q), Rh, "skin", aux=q).ell(c+hf*.108*q-hu*.022*q, (.013*q, .012*q, .014*q), Rh, "skin", .012*q)
    P.new(); P.ell(c+hu*.030*q-hf*.012*q, (.1185*q, .112*q, .118*q), Rh, "hair")
    P.ell(c-hu*.058*q+hf*.075*q, (.094*q, .096*q, .100*q), Rh, "hair", .010*q, 1)
    P.new()
    for sg in (-1, 1):
        o = .0150*q*max(.08, 1-blink)
        P.ell(c+hf*.0985*q+hr*sg*.040*q+hu*.002*q, (.0128*q, o, .0085*q), Rh, "eye")
        if detail: P.new(); P.cap(c+hf*.103*q+hr*sg*.030*q+hu*.030*q, c+hf*.095*q+hr*sg*.054*q+hu*.0305*q, .0026*q, .0022*q, "hair", .0); P.new()
    if detail:
        mu = c+hf*.1005*q-hu*.057*q; P.new(); P.cap(mu-hr*.0085*q+hu*.0045*smile*q, mu-hu*.001*smile*q, .0022*q, .0025*q, "lip", .0).cap(mu-hu*.001*smile*q, mu+hr*.0085*q+hu*.0045*smile*q, .0025*q, .0022*q, "lip", .0)
    P.new()
    # 목도리
    if scarf:
        n0 = nk+bu*.035*k; P.tor(n0+bf*.01, np.array([br, nrm(bu+bf*.12), nrm(np.cross(br, nrm(bu+bf*.12)))]), .092*k*(1.12 if child else 1), .042*k*1.05, "scarf", .0, .0)
        P.tor(n0-bu*.035*k+bf*.02, np.array([br, nrm(bu-bf*.18), nrm(np.cross(br, nrm(bu-bf*.18)))]), .098*k*(1.12 if child else 1), .040*k, "scarf", .0, .02)
        a = n0-bf*.10*k+br*.07*k; w = V(wind[0], 0, wind[1]); ws = min(1.6, np.linalg.norm(w)); d0 = nrm(-up*(1.15-.65*min(1, ws))+w*1.05-fw*.10)
        L = .135*k*(1.45 if child else 1.1)
        for i in range(5):
            wv = .20+.34*ws; d = nrm(d0+rt*wv*math.sin(t*(3+4*ws)-i*1.05)*.55+up*wv*math.sin(t*(3.7+4.4*ws)-i*1.25+1)*.75)
            b = a+d*L; P.cap(a, b, .036*k*1.1, .036*k*1.1, "scarf", 0); a = b
        P.new()
    if torch is not None:
        h, d = hands[1]; d = nrm(torch); P.cyl(h+d*.02, d, .021, .085, "torch"); P.cyl(h+d*.105, d, .029, .022, "torch"); P.new(); P.cyl(h+d*.128, d, .024, .003, "tglass", .001); P.new()
    return P, dict(hands=hands, head=c, neck=nk, hip=hip, torch=(hands[1][0]+nrm(torch)*.14 if torch is not None else None))

# ---------------------------------------------------------------- 그것
STRIDE = 1.4
HEADY = 3.62
class Path:
    """꺾은선을 부드럽게 이은 길. at(s) -> (x,z,yaw)"""
    def __init__(s, pts, n=60):
        p = np.array(pts, float); p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]]); o = []
        for i in range(1, len(p)-2):
            for u in np.linspace(0, 1, n, endpoint=False):
                a, b, c, d = p[i-1:i+3]; o.append(.5*(2*b+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
        o.append(p[-2]); s.p = np.array(o); s.s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s.p, axis=0).T))]); s.len = s.s[-1]
    def xz(s, d):
        if d < 0: a = nrm(s.p[1]-s.p[0]); return tuple(s.p[0]+a*d)
        if d > s.len: a = nrm(s.p[-1]-s.p[-2]); return tuple(s.p[-1]+a*(d-s.len))
        return float(np.interp(d, s.s, s.p[:, 0])), float(np.interp(d, s.s, s.p[:, 1]))
    def at(s, d, e=.5):
        x, z = s.xz(d); a = s.xz(d-e); b = s.xz(d+e); return x, z, math.atan2(b[0]-a[0], b[1]-a[1])
FOOTX = .30
def print_pos(path, n):
    x, z, y = path.at(n*STRIDE, 1.0); sg = -1 if n % 2 == 0 else 1
    return x+math.cos(y)*sg*FOOTX, z-math.sin(y)*sg*FOOTX, y
def prints(path, n0, n1, strength=lambda n: 1.):
    o = []
    for n in range(n0, n1+1):
        st = strength(n)
        if st > 0: x, z, y = print_pos(path, n); o.append([x, z, math.cos(y), math.sin(y), 1., st, 0])
    return np.array(o, np.float64).reshape(-1, 7)

def machine(path, tau, gy=lambda x, z: 0., head=(0., 0.), crouch=0., spin=0., t=0., stand=False, yaw_off=0., bow=0., parts=None, light=1., feet_planted=None, lod=0):
    """tau = '그것'의 시간으로 걸어간 거리. 길 방향으로 앞(등불)을 향한다. bow=고개 숙임 0..1"""
    P = Prims(); has = lambda n: parts is None or n in parts
    x, z, yaw = path.at(tau, 1.2); yb = yaw+yaw_off
    feet = []
    for j in (0, 1):
        p, lf, n, q = gait(tau, STRIDE, j, .64)
        if stand: p = round((tau/STRIDE-j)/2)*2*STRIDE+j*STRIDE if feet_planted is None else feet_planted[j]*STRIDE; lf = 0.; q = 0
        fx, fz, fy = path.at(p, 1.0); sg = -1 if j == 0 else 1
        fx += math.cos(fy)*sg*FOOTX; fz -= math.sin(fy)*sg*FOOTX
        g = gy(fx, fz); feet.append((V(fx, g+lf*.55, fz), lf, fy, q))
    g0 = .5*(gy(x, z)+min(feet[0][0][1]-feet[0][1]*.55, feet[1][0][1]-feet[1][1]*.55))
    bob = 0 if stand else .055*math.cos(2*math.pi*tau/STRIDE)
    sway = 0 if stand else .055*math.sin(math.pi*tau/STRIDE)
    br = .012*math.sin(t*1.1)
    hipy = 2.02+bob+br-crouch*1.12
    R = yawR(yb, .04+.05*bow+.25*crouch, -sway*.35); rt, up, fw = R
    hip = V(x, g0+hipy, z)+rt*(-sway)
    if has("legs"):
        for j, sg in ((0, -1), (1, 1)):
            f, lf, fy, q = feet[j]; Rf = yawR(fy, (.75*lf if q < .55 else -.35*lf) if lf else 0.); fr, fu, ff = Rf
            h = hip+rt*sg*.17-up*.02; an = f+fu*.13-ff*.05
            kn, an = ik(h, an, 1.13, 1.13, -fw+V(0, .15, 0))
            P.cap(h, kn, .044, .034, "metal", 0).cap(kn, an, .034, .026, "metal", 0).sph(kn, .062, "brass").sph(h, .07, "metal").sph(an, .045, "brass")
            o = rt*.045; P.cap(h+o-fw*.05, kn+o*.7-fw*.03, .010, .010, "brass", 0).cap(kn-o*.6+fw*.03, an-o*.5, .009, .009, "metal", 0)
            c = f+fu*.025; Rt = np.array([fr, fu, ff])
            P.new(); P.tor(c, Rt, .205, .021, "wood", .27).cap(c-fr*.2-ff*.17, c+fr*.2-ff*.17, .012, .012, "wood", 0).cap(c-fr*.2+ff*.03, c+fr*.2+ff*.03, .015, .015, "wood", 0).cap(c-fr*.17+ff*.22, c+fr*.17+ff*.22, .012, .012, "wood", 0)
            P.cap(c-fr*.062-ff*.42, c-fr*.062+ff*.42, .009, .009, "wood", 0).cap(c+fr*.062-ff*.42, c+fr*.062+ff*.42, .009, .009, "wood", 0).cap(c+ff*.0, an, .03, .03, "metal", 0); P.new()
        P.cyl(hip, rt, .085, .20, "metal", .01)
    B = hip+up*.52
    if has("box"):
        P.new(); P.box(B, (.36, .40, .30), R, "paint", .01, 0., 0, 5, .3)
    if has("roof"):
        rR = up*.46
        for sg in (-1, 1): P.box(B+rR+rt*sg*.215+up*.055, (.255, .020, .37), yawR(yb, .04+.05*bow+.25*crouch, -sway*.35-sg*.32), "paint", .008, 0, 0, 1, 2.)
    if has("mast"):
        a = B+rt*.30-fw*.20+up*.40; b = a+up*.58; P.cap(a, b, .014, .012, "metal", 0).sph(b, .03, "brass")
        for q in range(3):
            an = spin+q*2*math.pi/3; d = rt*math.cos(an)+fw*math.sin(an); tdir = -rt*math.sin(an)+fw*math.cos(an)
            P.cap(b, b+d*.19, .008, .008, "metal", 0); P.cup(b+d*.22, tdir, .055, .006, "brass")
    # 머리(탐조등)
    hp = head[1]+bow*.95; Rh = yawR(yb+head[0], .04+hp); hr, hu, hf = Rh
    N0 = B+up*.40+fw*.12; H = N0+up*(.78-.50*bow-.10*crouch)+fw*(.20+.62*bow)+rt*math.sin(head[0])*.05
    if has("head"):
        P.new(); mid = N0+up*(.42-.05*bow)-fw*(.10-.16*bow)
        P.cap(N0-up*.05, mid, .040, .034, "metal", .02).cap(mid, H-hf*.17, .034, .040, "metal", .02).sph(mid, .055, "brass")
        a = N0-fw*.12; b = mid-fw*.12-up*.05; P.cap(a, b, .010, .010, "black", 0).cap(b, H-hf*.2-hu*.10, .010, .010, "black", 0)
        P.new(); P.ell(H-hf*.035, (.405, .405, .20), Rh, "dish", .0).box(H+hf*.30, (.5, .5, .30), Rh, "dish", .0, .0, 1); P.new()
        P.cyl(H+hf*.0, hf, .405, .055, "dish", .015, R=Rh); P.new(); P.cyl(H+hf*.058, hf, .372, .008, "glass", .002, R=Rh); P.new()
        P.cyl(H+hf*.022, hf, .468, .006, "corona", .002, R=Rh)
        P.new(); P.tor(H+hf*.03, np.array([hr, hf, hu]), .505, .026, "brass")
        for q in range(4): an = math.pi/4+q*math.pi/2; d = hr*math.cos(an)+hu*math.sin(an); P.cap(H+d*.39-hf*.01, H+d*.505+hf*.02, .014, .012, "brass", 0)
        P.new()
    lp = lamp(H+hf*.10, hf, AMBER, 24*light, 58, 12, .55, .011, .40, .012) if light > 0 else None
    cor = lamp(H-hf*.02, -hf, AMBER, .55*light, 179, 178, .5, .02, 0, 1.) if light > 0 else None
    return P, dict(H=H, fw=hf, lamp=lp, corona=cor, hip=hip, box=B, feet=feet, pos=V(x, g0, z), yaw=yb, Rh=Rh,
                   occ=[[x, g0+1.95, z, 1.0, .34, .34], [feet[0][0][0], g0, feet[0][0][2], 2., .05, .05], [feet[1][0][0], g0, feet[1][0][2], 2., .05, .05]])

# ---------------------------------------------------------------- 관측소
DOOR = V(0., 0., -1.0)          # 문 앞 지면(집은 문 뒤 -z 쪽)
def station(door=0., lampon=0., lit=1., spin=0., y=0., inside_glow=True):
    """문은 +z(능선) 쪽. door=열림 0..1, lampon=지붕등"""
    P = Prims(); c = V(1.6, y+1.45, -4.1); hw, hh, hd = 3.3, 1.55, 2.4
    P.box(c, (hw, hh, hd), I3, "wall", .02)
    P.box(V(0, y+1.12, -1.75), (.50, 1.07, .30), I3, "wall", .01, 0, 1)        # 문 구멍
    P.new(); P.box(V(1.6, y+.02, -4.1), (hw+.12, .16, hd+.12), I3, "conc", .03)
    P.box(V(0, y+.02, -1.35), (.8, .10, .45), I3, "conc", .03)
    P.new()
    for sg in (-1, 1):
        a = .46; Rr = yawR(0, sg*a*1.0); P.box(c+V(0, hh+.52, sg*1.28), (hw+.42, .06, 1.62), Rr, "roof", .02)
        P.new(); P.box(c+V(0, hh+.66, sg*1.26), (hw+.44, .115, 1.60), Rr, "snow", .11, .10); P.new()
    for sx in (-1, 1): P.box(c+V(sx*(hw-.05), hh+.22, 0), (.05, .40, 1.2), I3, "wall", .01)   # 박공 메움
    P.new()
    # 문틀과 문
    for sx in (-1, 1): P.box(V(sx*.52, y+1.1, -1.66), (.05, 1.12, .06), I3, "iwood", .01)
    P.box(V(0, y+2.22, -1.66), (.60, .06, .07), I3, "iwood", .01)
    a = door*1.75; Rd = yawR(a); hinge = V(.47, y+1.11, -1.68); P.box(hinge-Rd[0]*.47, (.465, 1.06, .028), Rd, "door", .01); P.sph(hinge-Rd[0]*.84+Rd[2]*.05-V(0, .08, 0), .032, "brass")
    P.new()
    if inside_glow: P.box(V(0, y+1.12, -2.02), (.49, 1.06, .012), I3, "amberw", .001)
    # 창문
    for wx in (1.75, 3.55):
        P.new(); P.box(V(wx, y+1.62, -1.695), (.46, .42, .010), I3, "window", .002); P.new()
        for a_, b_ in (((-.5, .46), (.5, .46)), ((-.5, -.46), (.5, -.46)), ((-.5, -.46), (-.5, .46)), ((.5, -.46), (.5, .46))):
            P.box(V(wx+(a_[0]+b_[0])/2, y+1.62+(a_[1]+b_[1])/2, -1.67), (abs(a_[0]-b_[0])/2+.04, abs(a_[1]-b_[1])/2+.04, .035), I3, "iwood", .008)
        P.box(V(wx, y+1.12, -1.62), (.58, .035, .09), I3, "snow", .03)
    for c_, h_ in ((V(4.91, y+1.7, -4.3), (.01, .42, .5)), (V(3.2, y+1.7, -6.51), (.55, .42, .01)), (V(.2, y+1.7, -6.51), (.55, .42, .01))): P.new(); P.box(c_, h_, I3, "amberw", .002)
    P.new(); P.cap(V(3.9, y+3.4, -4.9), V(3.9, y+4.7, -4.9), .10, .10, "metal", 0).cone(V(3.9, y+4.8, -4.9), (0, 1, 0), .10, .20, .02, "metal")
    # 지붕 등대(빈 받침 → 등)
    P.new(); b = V(1.6, y+4.62, -4.1)
    for q in range(3): an = q*2.094+.5; P.cap(b+V(.5*math.cos(an), -.75, .5*math.sin(an)), b+V(0, .55, 0), .035, .03, "metal", 0)
    P.cyl(b+V(0, .56, 0), (0, 1, 0), .16, .03, "metal")
    if not lampon:   # 비어 있는 등 받침
        H = b+V(0, 1.08, 0); Rh = frame_z((.5, 0, 1)); P.tor(H, np.array([Rh[0], Rh[2], Rh[1]]), .50, .028, "metal")
        for q in range(3): an = math.pi/2+q*2.094; d_ = Rh[0]*math.cos(an)+Rh[1]*math.sin(an); P.cap(H+d_*.36, H+d_*.5, .014, .014, "metal", 0)
    if lampon:
        hf = nrm(V(math.sin(lampon_yaw[0]), -.02, math.cos(lampon_yaw[0]))); H = b+V(0, 1.08, 0); Rh = frame_z(hf)
        P.new(); P.ell(H-hf*.035, (.405, .405, .20), Rh, "dish").box(H+hf*.30, (.5, .5, .30), Rh, "dish", 0, 0, 1); P.new(); P.cyl(H, hf, .405, .055, "dish", .015, R=Rh); P.new(); P.cyl(H+hf*.058, hf, .372, .008, "glass", .002, R=Rh)
        P.new(); P.cyl(H+hf*.022, hf, .468, .006, "corona", .002, R=Rh).tor(H+hf*.03, np.array([Rh[0], hf, Rh[1]]), .505, .026, "brass").cap(b+V(0, .5, 0), H-V(0, .40, 0), .04, .04, "metal")
    # 풍속계 기둥, 안테나
    P.new(); a = V(6.6, y, -1.2); P.cap(a, a+V(0, 5.6, 0), .045, .03, "metal", 0); t = a+V(0, 5.6, 0)
    for q in range(3):
        an = spin+q*2.094; d = V(math.cos(an), 0, math.sin(an)); td = V(-math.sin(an), 0, math.cos(an)); P.cap(t, t+d*.32, .012, .012, "metal", 0); P.cup(t+d*.38, td, .09, .008, "metal")
    for q in (3.4, 4.3): P.cap(a+V(-.4, q, 0), a+V(.4, q, 0), .012, .012, "metal", 0)
    # 백엽상이 있던 자리: 다리만 남은 받침
    P.new(); s = V(-5.2, y, 6.8)
    for sx in (-1, 1):
        for sz in (-1, 1): P.cap(s+V(sx*.36, -.2, sz*.30), s+V(sx*.31, 1.05, sz*.25), .032, .03, "wood", 0)
    P.box(s+V(0, 1.06, 0), (.36, .03, .30), I3, "wood", .01)
    win = [lamp(V(wx, y+1.62, -1.60), (0, -.35, 1), (1., .60, .27), 1.7*lit, 88, 30, .5, .012, 0, 0.) for wx in (1.75, 3.55)] if lit > 0 else []
    if door > .03 and lit > 0: win.append(lamp(V(0, y+1.35, -2.0), (0, -.22, 1), (1., .60, .27), 9.*lit*door, 48, 18, .5, .022, 0, 0.))
    return P, win
lampon_yaw = [0.6]

# ---------------------------------------------------------------- 실내 세트
def room(z=0., x=0., w=3.4, win=(1.05, .62), wy=1.62, door=False, depth=3.2):
    """z 평면에 창(또는 문) 벽이 있는 방. 카메라는 -z 쪽"""
    P = Prims(); P.box(V(x, 1.4, z), (w, 1.7, .09), I3, "iwall", .0)
    if door: P.box(V(x, 1.02, z), (.52, 1.14, .3), I3, "iwall", .0, 0, 1)
    else: P.box(V(x, wy, z), (win[0], win[1], .3), I3, "iwall", .0, 0, 1)
    P.new(); P.box(V(x, -.06, z-depth/2), (w, .1, depth/2+.05), I3, "floor", .0); P.new()
    if door:
        for sx in (-1, 1): P.box(V(x+sx*.55, 1.04, z-.10), (.06, 1.16, .05), I3, "iwood", .01)
        P.box(V(x, 2.21, z-.10), (.68, .06, .05), I3, "iwood", .01)
    else:
        a, b = win
        for sx in (-1, 1): P.box(V(x+sx*(a+.03), wy, z-.09), (.05, b+.08, .05), I3, "iwood", .01)
        for sy in (-1, 1): P.box(V(x, wy+sy*(b+.03), z-.09), (a+.08, .05, .05 if sy > 0 else .11), I3, "iwood", .01)
        P.box(V(x, wy, z-.02), (.022, b, .022), I3, "iwood", .005).box(V(x, wy+.12, z-.02), (a, .018, .018), I3, "iwood", .005)
        P.new(); P.box(V(x, wy-b+.01, z+.12), (a, .05, .10), I3, "snow", .04)
    P.new(); return P
def table(P, x, z, w=1.1, d=.38, h=.78):
    P.new(); P.box(V(x, h, z), (w, .025, d), I3, "iwood", .008)
    for sx in (-1, 1):
        for sz in (-1, 1): P.box(V(x+sx*(w-.07), h/2-.03, z+sz*(d-.06)), (.03, h/2, .03), I3, "iwood", .005)
    return P
def radio(P, x, y, z, freq=0., s=1.):
    P.new(); P.box(V(x, y+.15*s, z), (.27*s, .15*s, .12*s), I3, "radio", .025); P.new()
    P.box(V(x+.06*s, y+.20*s, z-.120*s), (.165*s, .045*s, .006), I3, "dial", .003, 0, 0, 1, freq*.15*s)
    P.new(); P.cyl(V(x-.17*s, y+.19*s, z-.125*s), (0, 0, -1), .058*s, .012, "black", .006)
    for q in range(3): P.cyl(V(x-.02*s+.09*s*q, y+.075*s, z-.135*s), (0, 0, -1), .024*s, .016, "brass", .005)
    for q in range(5): P.box(V(x-.17*s, y+(.045+.02*q)*s, z-.121*s), (.06*s, .004*s, .004), I3, "black", .002)
    P.cap(V(x+.2*s, y+.30*s, z+.05), V(x+.34*s, y+.95*s, z+.12), .006, .003, "metal", 0); return P
def desklamp(P, x, y, z, on=1.):
    P.new(); P.cyl(V(x, y+.015, z), (0, 1, 0), .085, .015, "black", .006); P.cap(V(x, y, z), V(x-.04, y+.36, z), .009, .009, "brass", 0)
    P.new(); P.cone(V(x-.04, y+.40, z-.04), (0, 1, .15), .06, .125, .05, "shade").sph(V(x-.04, y+.345, z-.05), .032, "amberw")
    return lamp(V(x-.04, y+.36, z-.05), (0, -1, -.12), (1., .60, .27), 1.25*on, 100, 40, .16, .01, 0, .10)
def mug(P, x, y, z): P.new(); P.cyl(V(x, y+.05, z), (0, 1, 0), .042, .05, "red", .008); P.tor(V(x+.05, y+.05, z), np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), .025, .008, "red"); return P
