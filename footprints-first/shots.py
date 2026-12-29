"""장면 연출. 각 샷은 fn(t, d) -> uint8 이미지. 시간표는 SHOTS."""
import os, math, functools, numpy as np, cv2
import engine as en, world as w, actors as ac
from actors import V, Prims, STRIDE, human, machine, station, prints, mats, nrm, sm, lamp, AMBER
W = int(os.environ.get("FP_W", 960)); H = int(round(W*804/1920/2)*2)
FR = [0]                                  # 현재 전역 프레임(그레인용)
TAU0 = .7                                 # 문 앞에 섰을 때

def lerp(a, b, u): return a+(b-a)*u
def ease(t, d, a=0., b=1.): return sm(a*d, b*d, t)
def cam(p, tgt, f, hy):
    y = tgt if np.isscalar(tgt) else math.atan2(tgt[0]-p[0], tgt[1]-p[2]); return en.camera(p, y, f*W, hy*H, W, H)
def aim(p, tgt, f, at=.5):
    """tgt(3D점)이 화면 높이 at 에 오도록"""
    y = math.atan2(tgt[0]-p[0], tgt[2]-p[2]); d = math.hypot(tgt[0]-p[0], tgt[2]-p[2]); return en.camera(p, y, f*W, at*H+(tgt[1]-p[1])*f*W/d, W, H)
def R(c, E, L, P=None, lamps=(), ms=None, **k):
    arr = None if P is None else P.arr()
    k.setdefault("trees", L.get("trees")); return en.render(c, E, L, arr, ms or mats(), [l for l in lamps if l is not None], frame=FR[0], **k)
def cull(L, c, q, r=2.6):
    """카메라와 피사체 사이를 가리는 나무 치우기"""
    T = L["trees"]; a = np.array([c[0], c[2]]); b = np.array([q[0], q[1]]); e = b-a; p = T[:, [0, 2]]-a; u = np.clip((p@e)/(e@e), 0, 1)
    return T[np.hypot(*(p-u[:, None]*e).T) > r+u*.4]
def flick(t, a=.05): return 1+a*(math.sin(t*13.1)+math.sin(t*7.7+1)+math.sin(t*23.3+2))/2
def snowp(t, n=2600, v=(.45, -1.05, -.25), **k): return dict(n=n, t=t+40, v=v, **k)
def pstr(tau):
    """그것의 시간 tau 에서 발자국 n 의 진하기"""
    def f(n):
        s = STRIDE*(n-.64); return min(1., max(0., (tau-s)/.10+1.)) if tau < s+.2 else 1.
    return f

def _loc(fn):
    @functools.lru_cache(None)
    def g(*a):
        L = fn(*a); L["sprites"] = w.atlas(); return L
    return g
@_loc
def ST(): return w.loc_station()
@_loc
def LK(): return w.loc_lake()
RUN = ac.Path([(-70, -6), (-45, 2), (-20, -1), (0, 3), (20, 0), (45, 5), (75, 2)])                    # 도은이 달리는 길
@_loc
def FO(): return w.loc_forest(2, paths=(RUN,), clear=2.1)
BEND = ac.Path([(-46, -6), (-26, -5), (-12, -2), (-2, 6), (2, 18), (10, 30), (26, 38), (46, 40)])     # 계곡으로 꺾는 길
@_loc
def VA():
    L = w.loc_forest(7, amp=.0, paths=(BEND,), clear=2.6, dens=.92, name="valley"); L["top"] = w.top_sprite(); return L
HOME = ac.Path([(0, 60), (3, 40), (-2, 20), (0, 0), (2, -20), (-1, -45), (0, -70)])                   # 어린 날의 숲길(관측소→아이)
@_loc
def SW(): return w.loc_forest(5, paths=(HOME,), clear=3.6, dens=.62, name="stormw")
WALK = ac.Path([(-120, 0), (-60, 1.), (0, 0), (60, 1.), (120, 0)])
@_loc
def JR(): return w.loc_forest(9, amp=1.6, paths=(WALK,), clear=5.5, dens=.6, open_=lambda x, z: 1 if z > 4 else (.10 if z > -9 else 0), name="journey")
@functools.lru_cache(None)
def G(k): return w.ground({"ST": ST, "FO": FO, "VA": VA, "SW": SW, "JR": JR, "LK": LK}[k]())
def rev(p): return ac.Path(p.p[::-20])

# ================================================================= 1. 산꼭대기
def s01(t, d):
    L = ST(); u = ease(t, d, 0, .86); E = w.night(t, hfog=(-95, 26, .0011), cloud=.36, fogd=.00022)
    P, wl = station(spin=-t*2.2); p = V(lerp(92, 78, t/d), lerp(9.5, 7.0, u), lerp(-66, -57, t/d))
    c = cam(p, (4., -3.), 1.15, lerp(1.72, .57, u))
    return R(c, E, L, P, wl, snow=snowp(t, 1600, size=.007), fade=sm(.3, 3., t), expo=1.12)
def s02(t, d):
    L = ST(); E = w.night(t+20, hfog=(-95, 26, .0011), cloud=.36); P, wl = station(spin=-t*2.2); u = t/d
    c = aim(V(lerp(9.8, 6.6, u), lerp(4.6, 5.3, u), lerp(9.4, 4.6, u)), (1.6, lerp(3.9, 4.7, u), -4.1), 1.05, .50)
    return R(c, E, L, P, wl, snow=snowp(t+20, 2600), expo=1.12)
# ================================================================= 2. 발자국
def s03(t, d):
    L = ST(); E = w.dawn(t); P = ac.room(-1.72, 0., door=True, depth=6.); u = ease(t, d, 0, .8); z = lerp(-4.4, -2.15, u); mv = 1-ease(t, d, .70, .8)
    h, i = human((lerp(-.55, -.12, u), 0, z), .10*(1-u), s=u*2.3, step=.6, amp=mv, t=t, hood=True); P += h
    c = cam(V(.12, 1.42, lerp(-6.6, -6.2, t/d)), .0, 1.02, .47)
    return R(c, E, L, P, [lamp(V(1.6, 2.3, -5.6), (-.6, -.7, .8), (1., .6, .3), 2.6, 90, 30, .4, 0)], prints=prints(L["path"], 0, 118), snow=None, expo=.95, stepk=.95)
def s04(t, d):
    L = ST(); E = w.dawn(t+5); g = G("ST"); n = 2; x, z, y = ac.print_pos(L["path"], n); u = ease(t, d, .05, .36); m = 1-ease(t, d, .30, .37)
    tx, tz = x-.62, z+.10; a = V(tx-.5, 0, tz-1.9); b = V(tx, 0, tz); q = a+(b-a)*u
    h, _ = human((q[0], g(q[0], q[2]), q[2]), math.atan2(b[0]-a[0], b[2]-a[2])+.35*ease(t, d, .4, .55), s=1.96*u, step=.62, amp=m, ground=g, t=t)
    k = t/d; c = aim(V(x+1.05-.15*k, g(x, z)+.62, z-1.55+.12*k), (x-.22, g(x, z)+.12, z+.12), 1.12, .56)
    own = []
    for j in range(9):
        s = .62*j*.5+.1
        if s*2 < 1.96*u+.2: pp = a+(b-a)*min(1, s*2/1.96); sg = -1 if j % 2 else 1; yy = math.atan2(b[0]-a[0], b[2]-a[2]); own.append([pp[0]+math.cos(yy)*.075*sg, pp[2]-math.sin(yy)*.075*sg, math.cos(yy), math.sin(yy), 1., 1., 1])
    pr = np.vstack([prints(L["path"], 0, 40)]+([np.array(own)] if own else []))
    return R(c, E, L, h, prints=pr, dofp=(1.95, 6), damp=.10, expo=.95, occ=None)
def s05(t, d):
    L = ST(); E = w.dawn(t+12); P, wl = station(spin=-t*2.2, lit=.35, door=.8); g = G("ST"); u = ease(t, d, 0, 1)
    h, _ = human((-.55, g(-.55, 2.2), 2.2), .02, amp=0, t=t); P += h
    c = aim(V(lerp(-7.5, -9.5, u), lerp(6.2, 14.5, u), lerp(-13.5, -18.5, u)), (.3, 1., 3.), .80, lerp(.72, .74, u))
    return R(c, E, L, P, wl, prints=prints(L["path"], 0, 124), expo=.95)
def s06(t, d):
    L = ST(); E = w.dawn(t+20, cloud=.5); g = G("ST"); u = t/d; pth = L["path"]; x, z, y = pth.at(26+2.2*u); xx = x+1.5
    c = aim(V(xx, g(xx, z)+.95, z), (float(w.spine(120.))-1, g(float(w.spine(120.)), 120.), 120.), .80, .70)
    im = R(c, E, L, prints=prints(pth, 0, 124), expo=.95, fade=1-sm(d-1.0, d-.05, t)); return im
# ================================================================= 3. 첫째 밤
def s07(t, d):
    L = ST(); E = w.night(t+40, cloud=.30); x0 = 1.0; P = ac.room(-1.72, x0, win=(1.25, .70), wy=1.62); ac.table(P, x0+.45, -2.15); lk = ac.desklamp(P, x0+1.25, .805, -2.2, .8)
    ac.radio(P, x0+.62, .805, -2.15, .2); ac.mug(P, x0-.1, .805, -2.25)
    h, _ = human((x0-.72, 0, -2.75), .12, amp=0, hood=False, t=t, breathe=.02*math.sin(t*1.7)); P += h; g = G("ST")
    M, i = machine(L["path"], 118., g, spin=-t*2, t=t, stand=True, light=flick(t)); P += M; u = t/d
    c = cam(V(x0+.30, 1.52, lerp(-5.2, -4.75, u)), -.035, 1.05, lerp(.52, .515, u))
    return R(c, E, L, P, [lk, i["lamp"], i["corona"]], prints=prints(L["path"], 0, 124), snow=dict(n=0, t=0, v=(0, -1, 0)), expo=1.15)
def s08(t, d):
    L = ST(); g = G("ST"); E = w.night(t+50, cloud=.42, fogd=.0012); M, i = machine(L["path"], 118., g, spin=-t*2, t=t, stand=True, light=flick(t))
    u = t/d; p = V(1.2, 2.6, 34.); H_ = i["pos"]; c = aim(p, H_+V(0, 2.1, 0), lerp(3.7, 4.5, ease(t, d)), .53)
    return R(c, E, L, M, [i["lamp"], i["corona"]], prints=prints(L["path"], 0, 124), snow=snowp(t, 2600, v=(.8, -.9, -.2)), expo=1.15)
# ================================================================= 4. 둘째 밤
def s09(t, d):
    L = ST(); g = G("ST"); E = w.night(t+80, cloud=.30, fogd=.0018); tau = 34-1.15*t; M, i = machine(L["path"], tau, g, spin=-t*3, t=t, light=flick(t))
    u = t/d; c = aim(V(1.9, 1.35, 2.2), (.6, 3.2, 26.), lerp(1.15, 1.28, u), .50)
    return R(c, E, L, M, [i["lamp"], i["corona"]], occ=i["occ"], prints=prints(L["path"], 0, 40, pstr(tau)), snow=snowp(t, 2600), expo=1.15)
def s10(t, d):
    L = ST(); g = G("ST"); E = w.night(t+90, cloud=.3, fogd=.002); n = 14; land = STRIDE*(n+.64); tau = land+1.05*1.25-1.05*t; pth = L["path"]
    M, i = machine(pth, tau, g, spin=-t*3, t=t, light=flick(t)); x, z, y = ac.print_pos(pth, n)
    c = aim(V(x-1.75, g(x, z)+.72, z-1.55), (x-.05, g(x, z)+.33, z+.02), 1.0, .57)
    lift = (t-(1.25+STRIDE*1.28/1.05)); pf = None
    return R(c, E, L, M, [i["lamp"], i["corona"]], occ=i["occ"], prints=prints(pth, 0, 40, pstr(tau)), snow=snowp(t, 2200, v=(.3, -.95, -.2)), dofp=(2.35, 5), expo=1.35)
def s11(t, d):
    L = ST(); g = G("ST"); E = w.night(t+100, cloud=.3, fogd=.0014); tau = 43-1.15*t; pth = L["path"]; P, wl = station(spin=-t*2); M, i = machine(pth, tau, g, spin=-t*3, t=t, light=flick(t)); P += M; u = t/d
    c = aim(V(lerp(-19, -17.5, u), lerp(10.5, 12, u), lerp(13, 11, u)), (.6, 3.4, lerp(36, 30, u)), .80, .42)
    return R(c, E, L, P, wl+[i["lamp"], i["corona"]], occ=i["occ"], prints=prints(pth, 0, 60, pstr(tau)), snow=snowp(t, 2200), expo=1.2)
# ================================================================= 5. 도주
def s12(t, d):
    L = ST(); g = G("ST"); E = w.night(t+130, cloud=.3); x0 = 1.0; P = ac.room(-1.72, x0, win=(1.25, .70), wy=1.62); ac.table(P, x0+.2, -2.15); lk = ac.desklamp(P, x0+.95, .805, -2.2, .8*flick(t, .10))
    fr = .35*math.sin(t*1.1)+.12*math.sin(t*9)*(1 if math.sin(t*2.3) > .2 else .1); ac.radio(P, x0+.05, .805, -2.2, fr, 1.15); ac.mug(P, x0-.52, .805, -2.28)
    M, i = machine(L["path"], 17-.9*t, g, spin=-t*3, t=t, light=flick(t)); P += M; u = t/d
    c = aim(V(lerp(.30, .42, u), 1.06, lerp(-3.75, -3.5, u)), (x0-.32, 1.10, -2.2), 1.0, .62)
    return R(c, E, L, P, [lk, i["lamp"], i["corona"]], prints=prints(L["path"], 0, 30, pstr(17-.9*t)), dofp=(1.35, 4.5), expo=1.2)
def s13(t, d):
    L = ST(); g = G("ST"); E = w.night(t+140, cloud=.3); dr = sm(.25, .55, t); P, wl = station(door=dr, spin=-t*3); pth = L["path"]; tau = 10.2-1.1*t
    M, i = machine(pth, tau, g, spin=-t*3, t=t, light=flick(t)); P += M; s = max(0., t-.45)*4.2
    a = ac.Path([(0, -1.9), (-.2, -.7), (-1.6, .5), (-4.2, .6), (-9, -1.4), (-18, -5)]); x, z, y = a.at(s)
    if t > .4:
        tl = nrm(V(math.sin(y), -.16, math.cos(y))); h, hi = human((x, g(x, z), z), y, s=s, step=1.05, run=True, lean=.26, t=t, wind=(-math.sin(y)*1.2, -math.cos(y)*1.2), torch=tl, ground=g); P += h; wl.append(lamp(hi["torch"], tl, (1, .95, .82), 9, 24, 6, .3, .02))
    c = aim(V(-7.2, 1.25, -3.4), (.6, 2.0, 4.0), .80, .56)
    return R(c, E, L, P, wl+[i["lamp"], i["corona"]], occ=i["occ"]+([[x, 0, z, 1.6, .2, .15]] if t > .4 else []), prints=prints(pth, 0, 30, pstr(tau)), snow=snowp(t, 2600), expo=1.2)
def _runner(path, s, t, g, tdown=-.12, torchI=11, **k):
    x, z, y = path.at(s, 1.); td = nrm(V(math.sin(y+.05*math.sin(t*5)), tdown+.03*math.sin(t*9), math.cos(y+.05*math.sin(t*5))))
    h, i = human((x, g(x, z), z), y, s=s, step=1.05, run=True, lean=.26, t=t, wind=(-math.sin(y)*1.2, -math.cos(y)*1.2), torch=td, ground=g, **k)
    return h, i, lamp(i["torch"], td, (1, .95, .82), torchI, 23, 5, .3, .022), (x, z, y)
def s14(t, d):
    L = FO(); g = G("FO"); E = w.night(t+150, cloud=.3, fogd=.012, fog=(.020, .040, .085)); s = 46+4.1*t; P, hi, tl, (x, z, y) = _runner(RUN, s, t, g); back = rev(RUN); tau = back.len-(s-19)
    M, i = machine(back, tau, g, spin=-t*3, t=t, light=flick(t)); P += M; cx = x+1.0+.35*t
    c = aim(V(cx-.6, g(cx, z-6.5)+1.35, z-6.6), (x+.5, g(x, z)+1.05, z), .86, .55)
    return R(c, E, L, P, [tl, i["lamp"], i["corona"]], occ=near_occ(L, (x-8, z), 30)+[[x, g(x, z), z, 1.6, .2, .15]], trees=cull(L, c, (x, z)), snow=snowp(t, 2600), expo=1.45)
def near_occ(L, p, n):
    T = L["trees"]; o = np.argsort((T[:, 0]-p[0])**2+(T[:, 2]-p[1])**2)[:n]; return [[T[i, 0], T[i, 1], T[i, 2], T[i, 3], T[i, 4]*.36, .02] for i in o]
def s15(t, d):
    L = FO(); g = G("FO"); E = w.night(t+155, cloud=.3, fogd=.012, fog=(.020, .040, .085)); s = 66+3.6*(t-.32*max(0, t-1.1)**1.25 if t > 1.1 else t); s = 66+3.6*min(t, 1.2)+2.6*(1-math.exp(-max(0, t-1.2)*1.1)); x, z, y = RUN.at(s, 1.4)
    ph = s*math.pi/1.05; m = math.exp(-max(0, t-1.2)*.9); by = .05*abs(math.sin(ph))*m; rl = .014*math.sin(ph)*m; yy = y+.10*math.sin(t*1.3)*(1-m)*.4
    p = V(x, g(x, z)+1.42+by, z); td = nrm(V(math.sin(yy+rl*2), -.21-.02*math.sin(t*2), math.cos(yy+rl*2))); back = rev(RUN)
    c = cam(p, yy+rl, .74, .40+.02*math.sin(ph)*m)
    return R(c, E, L, None, [lamp(p+V(.25*math.cos(y), -.35, -.25*math.sin(y)), td, (1, .95, .82), 17, 25, 6, .3, .010)], occ=near_occ(L, (x+4, z), 26), prints=prints(back, 0, int(back.len/STRIDE)), snow=snowp(t, 2600), expo=1.5)
def s16(t, d):
    L = FO(); g = G("FO"); E = w.night(t+160, cloud=.3, fogd=.010, fog=(.020, .040, .085)); s = 84+4.0*t; P, hi, tl, (x, z, y) = _runner(RUN, s, t, g, -.16, 6); back = rev(RUN); tau = back.len-(s-13.5+.25*t)
    M, i = machine(back, tau, g, spin=-t*3, t=t, light=flick(t)*1.1); P += M; tl[12] = .003; x2, z2, y2 = RUN.at(s+4.6, 2.); p = V(x2, g(x2, z2)+.85, z2+.55)
    c = aim(p, (x-3., g(x, z)+1.75, z), .84, .47)
    return R(c, E, L, P, [tl, i["lamp"], i["corona"]], occ=near_occ(L, (x-10, z), 26), trees=cull(L, c, (x, z)), snow=snowp(t, 2800), prints=None, expo=1.45)
def s17(t, d):
    L = VA(); E = w.night(t+170, fogd=.0002, stars=0, moonI=0); s = 34+4.1*t; x, z, y = BEND.at(s, 1.); back = rev(BEND); tau = back.len-(s-8.5+.25*t); g = lambda a, b: 0.
    M, i = machine(back, tau, g, spin=-t*3, t=t, light=flick(t)); td = nrm(V(math.sin(y), -.12, math.cos(y)))
    h, hi = human((x, 0, z), y, s=s, step=1.05, run=True, lean=.26, t=t, wind=(-math.sin(y)*1.2, -math.cos(y)*1.2), torch=td); P = h; P += M; mx, mz, _ = BEND.at(s-3.2+.2*t, 3.)
    u = t/d; hgt = lerp(29, 33, ease(t, d)); c, b = en.look((mx-1.5, hgt, mz-5.5), (mx, 0, mz), .92*W, W, H)
    own = []; k0 = int((s-6)/1.05)
    for q in range(0, int(s/1.05)+1):
        if q*1.05 < 26: continue
        a, b_, yy = BEND.at(q*1.05); sg = -1 if q % 2 else 1; own.append([a+math.cos(yy)*.08*sg, b_-math.sin(yy)*.08*sg, math.cos(yy), math.sin(yy), 1., 1., 1])
    pr = np.vstack([prints(back, 0, int(back.len/STRIDE), pstr(tau)), np.array(own).reshape(-1, 7)])
    return R(c, E, L, P, [lamp(hi["torch"], td, (1, .95, .82), 26, 26, 6, .3, .03), i["lamp"], i["corona"]], occ=near_occ(L, (x-6, z), 26), prints=pr, basis=b, plane=0., snow=snowp(t, 2200, v=(.5, -1.4, -.2), box=(50, 34, 50), size=.016), expo=1.5)
# ================================================================= 6. 호수
CP = V(0., 0., 4.)                       # 금이 가는 곳
ICEP = ac.Path([(1.0, 120), (.4, 60), (0.0, 20), (0, 5.0), (-.5, -10), (-3, -40), (-6, -75)])         # 그것의 시간 방향: 앞쪽 물가 → 지나온 숲
@functools.lru_cache(None)
def CRK():
    pp = [ac.print_pos(ICEP, n)[:2] for n in range(60, 95)]; return w.cracks(CP[0], CP[2], avoid=pp)
def lakenight(t, **k): return w.night(t, sun=w.SUNL, cloud=.26, fogd=.0006, moonr=.030, moonI=6., glow=1.1, **k)
def s18(t, d):
    L = LK(); g = G("LK"); E = lakenight(t+190); s = 20+3.9*t; pth = ac.Path([(-7, -62), (-4, -40), (-1, -15), (0, 4)]); P, hi, tl, (x, z, y) = _runner(pth, s, t, g, -.10, 9)
    u = t/d; c = cam(V(lerp(20, 17, u), 1.7, lerp(-52, -48, u)), (-14., 2.), .62, .66)
    return R(c, E, L, P, [tl], occ=[[x, 0, z, 1.6, .2, .15]], snow=snowp(t, 1800), expo=1.25)
def s19(t, d):
    L = LK(); E = lakenight(t+200); g = lambda x, z: 0.; st = 1.5; u = min(1., t/st); s = 3.2*(u-.5*u*u)*st; P, _ = human((CP[0], 0, CP[2]-2.4+s), 0., s=s, step=.9, run=False, amp=1-ease(t, st, .8, 1.), t=t, lean=.10*(1-u))
    k = max(0, t-3.6); sh = .010*math.exp(-k*3)*math.sin(k*70) if t > 3.6 else 0
    c = aim(V(CP[0]+.75, .30+sh, CP[2]+2.35), (CP[0]-.06, .34, CP[2]), .92, .47)
    return R(c, E, L, P, occ=[[CP[0], 0, CP[2]-2.4+s, 1.6, .2, .15]], crack=CRK(), ckt=(t-3.6)*.85 if t > 3.6 else -1., snow=snowp(t, 1500), dofp=(2.4, 4), prints=None, expo=1.3)
def s20(t, d):
    L = LK(); E = lakenight(t+210); g = lambda x, z: 0.; tau = ICEP.len-54-0.0+0; s0 = 118.; tau = 146-1.1*t
    M, i = machine(ICEP, tau, G("LK"), spin=-t*3, t=t, light=flick(t)); P, _ = human((CP[0], 0, CP[2]), 0., amp=0, t=t, head=(.55*ease(t, d, .1, .5), 0), breathe=.03*math.sin(t*5)); P += M
    c = aim(V(CP[0]+1.35, 1.05, CP[2]+3.6), (CP[0]-1.0, 1.55, CP[2]-4), .95, .49)
    return R(c, E, L, P, [i["lamp"], i["corona"]], occ=i["occ"]+[[CP[0], 0, CP[2], 1.6, .2, .15]], crack=CRK(), ckt=4.+t, snow=snowp(t, 2000), expo=1.3)
def s21(t, d):
    L = LK(); E = lakenight(t+215); u = ease(t, d); P, _ = human((CP[0]-.45, 0, CP[2]-.4), .05, amp=0, t=t, head=(-.05, -.12))
    c = aim(V(CP[0]+.75, lerp(2.0, 2.6, u), CP[2]-3.2), (CP[0]+.25, .6, CP[2]+14), .82, lerp(.52, .50, u))
    return R(c, E, L, P, occ=[[CP[0]-.45, 0, CP[2]-.4, 1.6, .2, .15]], prints=prints(ICEP, 0, 100), crack=CRK(), ckt=7.+t, snow=snowp(t, 1700), expo=1.35)
def _step(t, d, child, L, E, pth, n0, g, sgn, **k):
    """발자국 속으로 한 발씩. sgn=+1: 길 번호가 커지는 쪽으로 걷기"""
    T0 = (.9, 2.9); dur = .85 if not child else .8; feet = []; pos = []
    for j in (0, 1):
        na = n0+sgn*j; tgt = ac.print_pos(pth, na); prv = ac.print_pos(pth, na-sgn*2); u = sm(T0[j], T0[j]+dur, t); sx = prv[0]+(tgt[0]-prv[0])*u; sz = prv[1]+(tgt[1]-prv[1])*u
        if j == 0: sx0, sz0 = sx, sz
        feet.append((V(sx, g(sx, sz)-.03*(u if u > .98 else 0), sz), math.sin(math.pi*u)*(.30 if not child else .26)*(1 if 0 < u < 1 else 0)))
    a = ac.print_pos(pth, n0); b = ac.print_pos(pth, n0+sgn); yaw = math.atan2((b[0]-a[0])*.0+pth.at((n0+sgn)*STRIDE)[0]-pth.at(n0*STRIDE)[0], pth.at((n0+sgn)*STRIDE)[1]-pth.at(n0*STRIDE)[1])
    bx = (feet[0][0][0]+feet[1][0][0])/2; bz = (feet[0][0][2]+feet[1][0][2])/2; L_ = .435*2*(.65 if child else 1); sp = math.hypot(feet[0][0][0]-feet[1][0][0], feet[0][0][2]-feet[1][0][2])/2; cr = max(0, 1-math.sqrt(max(.05, 1-(sp/(L_*1.02))**2)))
    left = 0 if ac.print_pos(pth, n0)[2] is not None else 0
    # 왼/오른발 순서 맞추기
    r = V(math.cos(yaw), 0, -math.sin(yaw)); f0, f1 = feet
    if (f0[0]-f1[0])@r > 0: f0, f1 = f1, f0
    k_ = .66 if child else 1.
    h, i = human((bx, g(bx, bz)+max(f0[1], f1[1])*.12, bz), yaw, amp=0, feet=[(f0[0]+V(0, f0[1], 0), f0[1]), (f1[0]+V(0, f1[1], 0), f1[1])], crouch=cr*1.9, child=child, t=t, lean=.10, **k); return h, i, a, b, yaw
def _hop(pth, S, child, g, t, **k):
    x, z, y = pth.at(S, 1.); k_ = dict(st=.27, footx=.27) if child else dict(st=.40, footx=.27); up_ = (.10 if child else .03)*abs(math.sin(math.pi*S/STRIDE)); gy = g(x, z)
    return human((x, gy+up_, z), y+math.pi, s=-S+STRIDE, step=STRIDE, run=True, amp=.65, lean=.12, child=child, t=t, **k_, **k)[0], (x, gy, z)
def s22(t, d):
    L = LK(); E = lakenight(t+225); g = lambda x, z: 0.; S0 = 80*STRIDE; S = S0+2.0-1.15*t; P, (x, y, z) = _hop(ICEP, S, False, g, t); mx, mz, _ = ICEP.at(S-.15)
    c = aim(V(mx-2.7, .62, mz), (mx, .34, mz), .92, .60)
    return R(c, E, L, P, prints=prints(ICEP, 0, 120), crack=CRK(), ckt=9.+t, snow=snowp(t, 1400), dofp=(2.7, 4), occ=[[x, 0, z, 1.6, .2, .15]], expo=1.45)
def s23(t, d):
    L = SW(); g = G("SW"); E = w.storm(t, fogd=.03); S0 = 40*STRIDE; S = S0+1.6-1.05*t; P, (x, y, z) = _hop(HOME, S, True, g, t, wind=(.6, .3)); mx, mz, _ = HOME.at(S-.15)
    c = aim(V(mx-2.7, g(mx, mz)+.62, mz), (mx, g(mx, mz)+.36, mz), .92, .60)
    return R(c, E, L, P, trees=cull(L, c, (mx, mz)), prints=prints(HOME, 0, 100), snow=snowp(t, 5200, v=(3.2, -1.3, .8), size=.009, shut=.026), blow=(.7, 3.5, .8), dofp=(2.7, 3), expo=1.6)
# ================================================================= 7. 기억
def _kid(s, t, g, path=HOME, sgn=-1, **k):
    x, z, y = path.at(s, 1.); y = y if sgn > 0 else y+math.pi; h, i = human((x, g(x, z), z), y, s=(s if sgn > 0 else -s), step=.40, child=True, t=t, wind=(1.0, .3), ground=g, lean=.12, **k); return h, i, (x, z, y)
def kidprints(s0, s1, now, path=HOME, sgn=-1):
    o = []
    for q in range(int(s0/.40), int(s1/.40)+1):
        s = q*.40
        if (sgn > 0 and s > now) or (sgn < 0 and s < now): continue
        x, z, y = path.at(s); y = y if sgn > 0 else y+math.pi; sg = -1 if q % 2 else 1; o.append([x+math.cos(y)*.06*sg, z-math.sin(y)*.06*sg, math.cos(y), math.sin(y), .70, 1., 1])
    return np.array(o).reshape(-1, 7)
def s24(t, d):
    L = SW(); g = G("SW"); E = w.storm(t+10); s = 66-.55*t; P, i, (x, z, y) = _kid(s, t, g, head=(.35*math.sin(t*.9), .1)); u = t/d
    c = aim(V(x+5.6, g(x, z)+1.7, z+lerp(5.6, 4.7, u)), (x-.8, g(x, z)+.75, z), .86, .60)
    return R(c, E, L, P, trees=cull(L, c, (x, z)), prints=kidprints(s, s+30, s), snow=snowp(t, 6500, v=(4.2, -1.4, .8), size=.009, shut=.028), blow=(1.6, 4.5, 1.6), expo=1.45)
def s25(t, d):
    """발자국을 따라가는 아이 — 저 앞에 빛"""
    L = SW(); g = G("SW"); E = w.storm(t+20, fogd=.10); s = 62-.60*t; P, i, (x, z, y) = _kid(s, t, g); tau = s-9.5; I = ease(t, d, .0, .5)
    M, mi = machine(HOME, tau, g, spin=-t*2, t=t, light=max(.02, I)*flick(t)); P += M; mi["lamp"][12] = .040
    c = aim(V(x+.85, g(x, z)+1.25, z-3.0), (x-.35, g(x, z)+1.5, z+7), .86, .52)
    ms = mats(glass=.9*I, corona=.6*I, paint=I)
    return R(c, E, L, P, [mi["lamp"], mi["corona"]] if I > .01 else [], ms, occ=mi["occ"][1:]+[[x, g(x, z), z, 1.1, .16, .12]], prints=np.vstack([prints(HOME, 0, 60, pstr(tau)), kidprints(s, s+30, s)]), trees=cull(L, c, (x, z+4)), snow=snowp(t, 6000, v=(3.4, -1.3, .6), size=.009, shut=.026), blow=(1.3, 4., 1.5), expo=1.35)
def s26(t, d):
    L = ST(); g = G("ST"); E = w.dawn(t+60, cloud=.55); P, wl = station(door=1., lit=.6, spin=-t*2); pth = L["path"]; u = t/d
    kd, _ = human((.05, g(0, -.9)+.08, -.95), 0., amp=0, child=True, t=t, head=(0, -.05)); P += kd
    for x, z, yaw, co in ((-1.5, 1.0, .9, "cloth"), (1.7, 1.7, -.5, "pack")): h, _ = human((x, g(x, z), z), yaw, amp=0, t=t, coat=co, scarf=False, head=(.5*math.sin(t*.5+x), .22)); P += h
    kp = kidprints(1.5, 150, 1e9, pth, 1); kp[:, 2:4] *= -1; kp[:, 4] = 1.6
    c = aim(V(lerp(-10.5, -11.5, u), lerp(4.4, 5.4, u), lerp(-2.5, -3.5, u)), (0., 1.0, 4.5), .84, .62)
    return R(c, E, L, P, wl, prints=kp, expo=.95)
# ================================================================= 8. 문
def s27(t, d):
    L = ST(); g = G("ST"); E = w.night(t+240, cloud=.3, fogd=.0012); P, wl = station(door=1., spin=-t*2); h, _ = human((0, .12, -1.35), 0., amp=0, t=t, head=(0, -.03), breathe=.015*math.sin(t*2)); P += h; u = ease(t, d)
    c = aim(V(lerp(1.7, 1.25, u), 1.25, lerp(11.8, 8.6, u)), (.55, 1.62, -1.6), 1.0, .50)
    return R(c, E, L, P, wl, prints=prints(L["path"], 0, 60), snow=snowp(t, 2600), expo=1.2)
WX = V(0, 0, -.95)
def _side(u=0.): return aim(V(-8.6+.5*u, 1.55, .75), (0., 2.12, .55), .80, .50)
def _arrive(t, stop, v=1.15): return TAU0+max(0., stop-t)*v if t < stop-.0 else TAU0
def s28(t, d):
    L = ST(); g = G("ST"); E = w.night(t+250, cloud=.3, fogd=.0012); P, wl = station(door=1., spin=-t*2); stop = 5.9; tau = _arrive(t, stop); pth = L["path"]
    M, i = machine(pth, tau, g, spin=-t*3*(1 if t < stop else math.exp(-(t-stop))), t=t, light=flick(t)); P += M; h, _ = human((0, .12, WX[2]), 0., amp=0, t=t, head=(0, -.30*ease(t, d, .3, .8))); P += h
    return R(_side(t/d), E, L, P, wl+[i["lamp"], i["corona"]], occ=i["occ"], prints=prints(pth, 0, 40, pstr(tau+.6)), snow=snowp(t, 2600), expo=1.2)
def s29(t, d):
    L = ST(); g = G("ST"); E = w.night(t+260, cloud=.3); a = ease(t, d, .22, .62); b = ease(t, d, .55, .92); pth = L["path"]
    M, i = machine(pth, TAU0, g, spin=0., t=t, stand=True, yaw_off=math.pi*a*-1, bow=.62*b, light=flick(t)*(1+.4*a), feet_planted=(0, 1)); i["lamp"][12] = .010
    c, bs = en.look((lerp(.22, .12, t/d), 1.30, -1.45), i["H"]*.7+V(.0, 3.2, 1.3)*.3-V(0, .12, 0), .72*W, W, H)
    return R(c, E, L, M, [i["lamp"], i["corona"]], basis=bs, plane=0., trees=None, snow=snowp(t, 3000, v=(.3, -.9, -.2)), expo=lerp(1.25, 1.0, a), thr=lerp(.9, .7, a))
def s30(t, d):
    L = ST(); E = w.night(t+270, cloud=.3); bl = max(math.exp(-((t-2.35)/.07)**2), 0); P = Prims(); k = ease(t, d, 0, .4)
    h, _ = human((0, .12, WX[2]), 0., amp=0, t=t, detail=True, blink=bl, head=(0, -.16-.03*math.sin(t*.8)), smile=.6*ease(t, d, .45, .8), breathe=.02*math.sin(t*2)); P += h; P2 = ac.room(-1.72, 0., door=True, depth=2.); P2 = Prims(); P2.box(V(0, 1.1, -2.6), (1.6, 1.6, .05), ac.I3, "amberw"); P2.new(); P2.box(V(0, 1.2, -1.75), (3., 1.8, .06), ac.I3, "wall").box(V(0, 1.02, -1.75), (.52, 1.14, .3), ac.I3, "wall", 0, 0, 1); P += P2
    lp = lamp(V(.16, 2.35, .75), (-.10, -.34, -1.), AMBER, 3.2*lerp(.45, 1., k)*flick(t), 75, 30, .5, 0, .40, .02)
    c = aim(V(.12, 1.76, lerp(.14, .04, t/d)), (0.0, 1.79, WX[2]+.1), .92, .50); ms = mats(amberw=.35)
    return R(c, E, L, P, [lp], ms, plane=0., trees=None, dofp=(.93, 3.5), expo=1.0, snow=snowp(t, 1500, size=.006, v=(.2, -.7, -.1)), stepk=.95)
def _duo(t, d, E, tau, yo, bow, cr, L, P, wl, light=1., spin=0., look_=-.30, hz=None, ms=None, snowt=None, stand=True, hx=0., arms=None, camu=0., c=None, strength=None, **k):
    g = G("ST"); pth = L["path"]; M, i = machine(pth, tau, g, spin=spin, t=t, stand=stand, yaw_off=yo, bow=bow, crouch=cr, light=light, feet_planted=(0, 1) if stand else None); P += M
    h, hi = human((hx, .12 if hz is None else (.12 if hz < -.8 else g(0, hz)), WX[2] if hz is None else hz), 0., amp=0, t=t, head=(0, look_), arms=arms); P += h; i["lamp"] and i["lamp"].__setitem__(12, .010)
    return R(c if c is not None else _side(camu), E, L, P, wl+[i["lamp"], i["corona"]], ms, prints=prints(pth, 0, 60, strength or pstr(tau+.6)), snow=snowp(t if snowt is None else snowt, 3000, v=(.35, -.95, -.2)), expo=1.1, **k)
def s31(t, d):
    L = ST(); E = w.night(t+280, cloud=.3, fogd=.0012); P, wl = station(door=1., spin=0.); u = ease(t, d, 0, .75)
    return _duo(t, d, E, TAU0, -math.pi, .62+.25*u, .30*u, L, P, wl, light=1.2*flick(t), look_=-.24)
# ================================================================= 9. 거꾸로
def s32(t, d):
    """눈이 멎고, 되오른다. 그것이 돌아서서 '떠난다'"""
    L = ST(); E = w.night(290-t, cloud=.3, fogd=.0012); P, wl = station(door=1., spin=0.); a = 1-ease(t, 3.0, .15, 1.); st = 3.0; tau = TAU0+max(0, t-st)*1.25; spd = lambda q: -q
    ts = 5.-(max(0, t-.7)**1.5)*.55
    return _duo(t, d, E, tau, -math.pi*a, .87*a, .30*a, L, P, wl, light=flick(t)*1.1, spin=max(0, t-2)*3, stand=t < st, look_=-.24+.15*(1-a), snowt=ts, camu=0.)
def s33(t, d):
    L = ST(); g = G("ST"); E = w.night(300-t, cloud=.3, fogd=.0010); P, wl = station(door=1., spin=t*2); tau = 20+1.35*t; pth = L["path"]; M, i = machine(pth, tau, g, spin=t*3, t=t, light=1.2*flick(t)); P += M; h, _ = human((0, .12, WX[2]), 0., amp=0, t=t); P += h; u = ease(t, d)
    c = aim(V(lerp(-6.5, -7.5, u), lerp(8.5, 11.5, u), lerp(-13, -15, u)), (.8, 4., 34.), .92, .40); i["lamp"][12] = .03
    return R(c, E, L, P, wl+[i["lamp"], i["corona"]], occ=i["occ"], prints=prints(pth, 0, 60, pstr(tau)), snow=snowp(30-t*1.1, 2800), expo=1.2)
def s34(t, d):
    """손을 대자 꺼진다 → 그것의 시간으로는 켜진다"""
    L = ST(); E = w.night(310, cloud=.3); P, wl = station(door=1., spin=0.); T1 = 2.7; T2 = 6.0; rv = t > T2; q = t if not rv else T1+.9-(t-T2)*.9   # 되감기
    r = ease(q, T1, .1, .95); I = 1-sm(T1, T1+.75, q); I = I*(1+.0*q); g = G("ST"); M, i = machine(L["path"], TAU0, g, stand=True, yaw_off=-math.pi, bow=.42, crouch=1.02, light=0., feet_planted=(0, 1)); D = i["H"]; f = i["fw"]
    hz = float(D[2])-.66; tgt = D+f*(.12+.30*(1-r))-i["Rh"][1]*(.20+.42*(1-r))+V(.02, 0, 0); arm = [None, tgt]
    ms = mats(glass=max(.004, I), corona=max(.004, I), paint=max(0., I)); c = aim(V(-3.0, 1.95, D[2]-.75+.10*t/d), (0, D[1]-.22, D[2]-.16), .92, .50); snt = 5+min(q, 9)*.5
    return _duo(t, d, E, TAU0, -math.pi, .42, 1.02, L, P, [[*l[:6], *(np.array(l[6:9])*.3), *l[9:]] for l in wl], light=I*.22 if I > .01 else 0., look_=-.18, hz=hz, ms=ms, snowt=snt, arms=arm, c=c)
# ================================================================= 10. 작업실
ORDER = ["mast", "roof", "head", "box", "legs"]
SEAS = [((.62, .74, 1.0), 1.6), ((.88, 1.0, .78), 2.2), ((1.0, .92, .70), 2.8), ((1.0, .70, .42), 2.2), ((.62, .74, 1.0), 1.6), ((.92, .98, .88), 2.2)]
def workshop(k, t, light=0., cu=0.):
    """k=떼어낸 부품 수(0..5)"""
    L = ST(); P = ac.room(1.6, 0., w=6., win=(1.15, .75), wy=1.85, depth=5.); col, I = SEAS[k % 6]; ac.table(P, 2.15, .55, 1.0, .5); lk = ac.desklamp(P, 2.95, .805, .75, 1.6)
    on = [p for i_, p in enumerate(ORDER) if i_ >= k]; pth = ac.Path([(-.7, 6.), (-.7, -.2), (-.7, -8.)]); s0 = float(np.interp(.2, [0, 1], [6.0, 6.2]))
    M, i = machine(pth, 5.6, lambda x, z: -.02, stand=True, crouch=1.02, bow=.35, yaw_off=.5, light=light, parts=on, t=0, feet_planted=(3.5, 4.5)); P += M
    if k >= 1: b = V(1.45, .84, .42); P.new(); [P.cap(b, b+V(.2*math.cos(q*2.09), 0, .2*math.sin(q*2.09)), .008, .008, "metal", 0).cup(b+V(.22*math.cos(q*2.09), .02, .22*math.sin(q*2.09)), (0, 1, 0), .055, .006, "brass") for q in range(3)]
    if k >= 2: P.new(); [P.box(V(2.2+.06*q, .83+.045*q, .75), (.255, .020, .37), ac.yawR(.2*q), "paint", .008, 0, 0, 1, 2.) for q in range(2)]
    if k >= 3:
        f = nrm(V(-.15, .22, -1)); H_ = V(2.5, 1.22, .80); Rh = ac.frame_z(f); P.new(); P.ell(H_-f*.035, (.405, .405, .20), Rh, "dish").box(H_+f*.3, (.5, .5, .3), Rh, "dish", 0, 0, 1); P.new(); P.cyl(H_, f, .405, .055, "dish", .015, R=Rh); P.new(); P.cyl(H_+f*.058, f, .372, .008, "glass", .002, R=Rh); P.new(); P.tor(H_+f*.03, np.array([Rh[0], f, Rh[1]]), .505, .026, "brass")
    if k >= 4: P.new(); P.box(V(.25, .36, .75), (.36, .40, .30), ac.yawR(.35), "paint", .01, 0, 0, 5, .3)
    if k >= 5:
        for q in range(4): P.new(); z = .55-.17*q; P.cap(V(-2.2, .02, z), V(-1.1, .02, z+.04), .040, .030, "metal", 0).sph(V(-1.1, .03, z+.04), .062, "brass")
        for q in range(2): c_ = V(-2.35+.55*q, .5, 1.42); RR = np.array([[1., 0, 0], [0, 0, -1], [0, 1., 0]]); P.new(); P.tor(c_, RR, .205, .021, "wood", .27); [P.cap(c_+V(-.2, y_, 0), c_+V(.2, y_, 0), .012, .012, "wood", 0) for y_ in (-.17, .03, .22)]
    pose = [((-1.75, -.75), 1.0), ((-1.6, -.35), 1.1), ((.35, -.35), -.9), ((.95, -.2), -.7), ((1.0, -.3), .5), ((1.25, -.15), .45)][min(k, 5)]
    tg = i["box"]+V(0, .25, 0) if k < 4 else V(1.7, .95, .4); (hx, hz), hy_ = pose
    h, _ = human((hx, -.02, hz), hy_, amp=0, hood=False, t=t, head=(0, .22), arms=[None, V(hx, 0, hz)+V(math.sin(hy_)*.38, 1.12, math.cos(hy_)*.38)], scarf=k in (0, 3, 4)); P += h
    E = w.dawn(0, stars=0, cloud=.4, zen=tuple(.35*c for c in col), hor=tuple(.9*c for c in col), cloudcol=tuple(.9*c for c in col), ambcol=(.050, .052, .062), suncol=(.0, .0, .0), glow=0, fogd=.0004, fog=tuple(.5*c for c in col))
    if k % 6 in (1, 2, 3, 5): E[38] = 1.; E[39] = 1. if k % 6 == 3 else 0.
    E[3:6] = .001; wn = lamp(V(0, 1.95, 1.72), (-.06, -.45, -1), col, 4.2*I, 78, 20, 1.2, .003); E[35] *= 1.
    c = aim(V(lerp(-.25, .25, cu), 1.62, -4.7), (.25, 1.30, .5), .80, .53); ls = [lk, wn]+([i["lamp"], i["corona"]] if light > 0 else [])
    return c, E, L, P, ls, mats(glass=max(.004, light), corona=max(.004, light), paint=light)
def _wk(k, t, light, cu):
    c, E, L, P, ls, ms = workshop(k, t, light, cu); return R(c, E, L, P, ls, ms, selfsh=False, trees=None, expo=1.15, snow=snowp(t, 260, v=(.04, -.03, .02), box=(9, 5, 9), size=.0035, amt=.35))
def s35(t, d):
    q = t/d*6.; k = min(5, int(q)); f = q-k; im = _wk(k, t, 0., t/d*.5)
    if f > .82 and k < 5: b = _wk(k+1, t, 0., t/d*.5); a = sm(.82, 1., f); im = cv2.addWeighted(im, 1-a, b, a, 0)
    return im
def s36(t, d):
    T1 = d*.62; q = min(4.999, t/T1*5); k = 5-int(q); f = q-int(q); k = max(0, k); L_ = 0. if t < T1 else ease(t-T1, d-T1, .05, .7)*flick(t)
    if t >= T1: k = 0
    im = _wk(k, t, L_, .5+t/d*.5)
    if f > .72 and k > 0 and t < T1: b = _wk(k-1, t, 0., .5+t/d*.5); a = sm(.72, 1., f); im = cv2.addWeighted(im, 1-a, b, a, 0)
    return im
def s37(t, d):
    L = ST(); E = w.night(t+330, hfog=(-95, 26, .0011), cloud=.36); on = ease(t, d, .34, .46); ac.lampon_yaw[0] = .95-.10*t; P, wl = station(spin=-t*2.2, lampon=1.); g = G("ST"); u = t/d
    f = nrm(V(math.sin(ac.lampon_yaw[0]), -.02, math.cos(ac.lampon_yaw[0]))); H_ = V(1.6, 5.70, -4.1); ls = [lamp(H_+f*.1, f, AMBER, 95*on, 16, 5, .5, .028, 0, .012), lamp(H_-f*.02, -f, AMBER, 1.2*on, 179, 178, .5, .02, 0, 1.)] if on > 0 else []
    h, _ = human((-2.9, g(-2.9, 1.2), 1.2), math.pi+1.0, amp=0, t=t, head=(0, -.38)); P += h
    c = aim(V(lerp(-6.2, -5.6, u), lerp(1.7, 1.9, u), lerp(8.6, 7.8, u)), (1.0, 3.7, -3.4), .86, .50)
    return R(c, E, L, P, wl+ls, mats(glass=max(.004, on), corona=max(.004, on)), snow=snowp(t+20, 2800), expo=1.15)
# ================================================================= 11. 여정
def s38(t, d):
    L = JR(); g = G("JR"); sp = 1.6+4.6*ease(t, d, .12, .5)*(1-.75*ease(t, d, .80, 1.)); s = 30+np.trapezoid([1.6+4.6*ease(q, d, .12, .5)*(1-.75*ease(q, d, .80, 1.)) for q in np.linspace(0, t, 40)], np.linspace(0, t, 40))
    M, i = machine(WALK, s, g, spin=t*4, t=t, light=1.15*flick(t)); yr = 5.2*ease(t, d, .16, .92)+0.; ph = (yr % 1.)       # 거꾸로 도는 해: 겨울→가을→여름→봄→겨울
    sn = 1-w.SS(.10, .26, ph)+w.SS(.80, .94, ph); aut = float(w.SS(.12, .24, ph)*(1-w.SS(.38, .5, ph))); green = float(1-sn); dl = green*(.5+.5*math.cos(2*math.pi*(ph-.5)))
    N = w.night(400-t, cloud=.36, fogd=.0022, sun=w.SUN); D = w.dawn(400-t, sun=(-.5, .42, -.55), suncol=(1.5, 1.32, 1.05), zen=(.16, .30, .58), hor=(.55, .62, .70), ambcol=(.24, .30, .40), fog=(.42, .50, .58), fogd=.0022, cloudcol=(.8, .8, .82))
    E = N*(1-dl)+D*dl; a0 = -math.pi*.25-2*math.pi*yr*3; E[38] = green; E[39] = aut; E[25] = 1-green
    x, z, y = WALK.at(s); c = aim(V(x+.9-.02*t, g(x, z-7)+1.45, z-7.6), (x+.9, g(x, z)+2.05, z), .68, .52); i["lamp"][12] = .02*(1-.7*dl)
    return R(c, E, L, M, [i["lamp"], i["corona"]], occ=i["occ"], prints=prints(WALK, int(s/STRIDE)-14, int(s/STRIDE)+2, lambda n: pstr(s)(n)*(1-green)), snow=snowp(60-t*2.4, int(3000*(1-green)), v=(.3, -1.1, -.2)) if green < .95 else None, expo=lerp(1.2, .85, dl))
# ================================================================= 12. 그 밤
def s39(t, d):
    """아이의 시선: 빛이 나를 바라보며 뒷걸음질친다"""
    L = SW(); g = G("SW"); E = w.storm(t+60); s = 56-.62*t; tau = s-6.2; P, i, (x, z, y) = _kid(s, t, g, head=(0, -.18)); I = .35+.65*ease(t, d, 0, .35)
    M, mi = machine(HOME, tau, g, spin=-t*2, t=t, bow=.22, light=I*flick(t)); P += M; mi["lamp"][12] = .017
    c = aim(V(x-1.05, g(x, z)+1.05, z-2.9), (x+.35, g(x, z)+2.2, z+6), .84, .47)
    return R(c, E, L, P, [mi["lamp"], mi["corona"]], occ=[[x, g(x, z), z, 1.1, .16, .12]]+mi["occ"][1:], prints=np.vstack([prints(HOME, 0, 60, pstr(tau)), kidprints(s, s+30, s)]), trees=cull(L, c, (x, z+5)), snow=snowp(t, 6000, v=(3.0, -1.2, .5), size=.009, shut=.026), blow=(.9, 3.6, 1.4), expo=1.25)
def s40(t, d):
    """옆에서: 뒷걸음질로 길을 내주는 등불과 따라 걷는 아이"""
    L = SW(); g = G("SW"); E = w.storm(t+80, fogd=.034); s = 44-.72*t; tau = s-4.9; P, i, (x, z, y) = _kid(s, t, g, head=(0, -.22)); M, mi = machine(HOME, tau, g, spin=-t*2, t=t, bow=.30, light=1.1*flick(t)); P += M; mi["lamp"][12] = .016
    xm, zm = mi["pos"][0], mi["pos"][2]; mz = (z+zm)/2-.6; c = aim(V(9.2, g(9.2, mz)+1.55, mz), (0, g(0, mz)+1.75, mz), .84, .55); T = dict(L); tr = L["trees"]; T["trees"] = tr[~((tr[:, 0] > 2.) & (tr[:, 0] < 10) & (abs(tr[:, 2]-mz) < 9))]
    return R(c, E, T, P, [mi["lamp"], mi["corona"]], trees=cull({'trees': cull(T, c, (x, z), 3.4)}, c, (xm, zm), 3.4), occ=[[x, g(x, z), z, 1.1, .16, .12]]+mi["occ"][1:], prints=np.vstack([prints(HOME, 0, 60, pstr(tau)), kidprints(s, s+30, s)]), snow=snowp(t, 6000, v=(1.0, -1.25, 3.0), size=.009, shut=.026), blow=(.7, 3.2, 1.2), expo=1.25)
def s41(t, d):
    """그것의 시간: 눈이 되오르는 숲을, 아이에게로 걸어온다"""
    L = SW(); g = G("SW"); E = w.storm(140-t*.6, fogd=.034, wind=1.); kx, kz, ky = HOME.at(62.); stop = 5.4; u = min(1., t/stop); end = 62-2.55; tau = end-1.30*max(0, stop-t) if t < stop else end; k = ease(t, d, .50, .86)
    n = round(end/STRIDE); M, mi = machine(HOME, tau, g, spin=t*2*(1-k), t=t, bow=.18+.62*k, crouch=.98*k, light=(1.1-.45*k)*flick(t, .03)); mi["lamp"][12] = lerp(.018, .012, k); P = M
    h, i = human((kx, g(kx, kz), kz), ky+math.pi, amp=0, child=True, t=140-t*.6, head=(0, -.30*(1-k)-.06), wind=(.5*(1-k), .2)); P += h; v = ease(t, d)
    c = aim(V(kx+lerp(1.3, 3.4, v), g(kx, kz)+lerp(1.0, 1.15, v), kz-lerp(3.1, 1.5, v)), (kx-.05, g(kx, kz)+lerp(1.75, 1.42, k), kz+1.5), .80, .50)
    st = 60-(t if t < 6.5 else 6.5+(1-math.exp(-(t-6.5)*.8))/.8)*1.0
    return R(c, E, L, P, [mi["lamp"], mi["corona"]], occ=[[kx, g(kx, kz), kz, 1.1, .16, .12]], prints=prints(HOME, 0, 60, pstr(tau)), trees=cull(L, c, (kx, kz+3)), snow=snowp(st, 5200, v=(.9, -1.25, .4), size=.009, shut=.020), blow=(.45*(1-.6*k), -1.5, 1.2), expo=1.2, fade=1-sm(d-1.9, d-.15, t))
def s42(t, d):
    """지붕에 불이 켜진 관측소 — 끝"""
    L = ST(); E = w.night(t+360, hfog=(-95, 26, .0011), cloud=.36, fogd=.00022); ac.lampon_yaw[0] = 2.35-.13*t; P, wl = station(spin=-t*2.2, lampon=1.); f = nrm(V(math.sin(ac.lampon_yaw[0]), -.02, math.cos(ac.lampon_yaw[0]))); H_ = V(1.6, 5.70, -4.1)
    ls = [lamp(H_+f*.1, f, AMBER, 260, 13, 3, .5, .030, 0, .0), lamp(H_-f*.02, -f, AMBER, 3., 179, 178, .5, .03, 0, 1.)]; u = t/d
    c = cam(V(lerp(80, 84, u), 7.4, lerp(-58, -61, u)), (4., -3.), 1.15, .70)
    return R(c, E, L, P, wl+ls, voln=44, snow=snowp(t, 1600, size=.007), expo=1.12, fade=sm(.1, 1.4, t)*(1-sm(d-1.6, d-.2, t)))

# ================================================================= 시간표: (샷, 길이, [(내레이션, 샷 안 시각)])
SHOTS = [
 (s01, 13.2, [("a1", 3.0), ("a2", 7.0)]), (s02, 8.2, [("a3", .5), ("a4", 2.9)]),
 (s03, 4.9, [("b1", 1.2)]), (s04, 5.6, [("b2", .7)]), (s05, 8.0, [("b3", .7), ("b4", 4.9)]), (s06, 6.6, []),
 (s07, 5.8, [("c1", 1.8)]), (s08, 9.6, [("c2", .9), ("c3", 5.0)]),
 (s09, 8.2, [("d1", .8), ("d2", 3.7)]), (s10, 6.8, [("d3", 1.5)]), (s11, 8.0, [("d4", .7), ("d5", 5.2)]),
 (s12, 6.8, [("e1", 1.7)]), (s13, 3.6, [("e2", 1.3)]), (s14, 3.6, [("e3", 1.6)]), (s15, 4.4, []), (s16, 4.9, [("e4", .9)]), (s17, 6.6, [("e5", 2.6)]),
 (s18, 6.8, [("f0", 1.5)]), (s19, 7.0, [("f1", .3)]), (s20, 2.8, []), (s21, 9.6, [("f2", .5), ("f3", 5.3)]), (s22, 5.6, [("f4", .5)]), (s23, 4.2, [("f5", .4)]),
 (s24, 8.6, [("g1", .9), ("g4", 4.6)]), (s25, 5.8, [("g2", 2.6)]), (s26, 6.4, [("g3", .9)]),
 (s27, 7.4, [("h1", .8), ("h2", 4.7)]), (s28, 8.8, [("h3", 4.9)]), (s29, 8.6, [("h4", 1.3)]), (s30, 5.6, [("h5", 1.6)]), (s31, 4.4, []),
 (s32, 7.8, [("i1", 1.0), ("i2", 4.3)]), (s33, 4.4, []), (s34, 8.6, [("i3", 1.4)]),
 (s35, 7.0, [("i4", .9)]), (s36, 5.8, [("i5", .4)]), (s37, 6.4, [("i6", .8)]),
 (s38, 10.4, [("j1", .9), ("j2", 3.8)]), (s39, 6.6, [("j3", 1.0)]), (s40, 5.0, [("j4", 2.5)]), (s41, 11.4, [("j5", 1.2)]), (s42, 11.5, []),
]
FPS = 24
def table():
    o = []; f = 0
    for fn, d, n in SHOTS: k = int(round(d*FPS)); o.append((fn, f, k, n)); f += k
    return o, f
def frame(i, tb=None):
    tb = tb or table()[0]
    for fn, f0, k, _ in tb:
        if f0 <= i < f0+k: FR[0] = i; return fn((i-f0)/FPS, k/FPS)
if __name__ == "__main__":
    o, f = table(); print(len(o), "shots", f, "frames", f/FPS, "s")
