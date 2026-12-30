"""키프레임 렌더(색+깊이) -> 24fps 영상. 깊이 재투영으로 카메라를 부드럽게 잇고, 빛줄기, 입김, 눈보라, 필름 룩을 더함."""
import os, sys, json, math, subprocess, numpy as np, cv2, look
from numba import njit, prange
SP = os.environ.get("SP", "/tmp/claude-0/s/714883498024/scratchpad"); W, H = 1920, 804; FPS = 24; RD = f"{SP}/r"
cv2.setNumThreads(1)
def cammat(c, w=W, h=H):
    """(loc, 3x3 [오른쪽, 위, 뒤], f픽셀)"""
    loc = np.array(c["loc"], float); d = np.array(c["to"], float)-loc; d /= np.linalg.norm(d); up = np.array([0, 0, 1.]) if abs(d[2]) < .9999 else np.array([0, 1., 0]); r = np.cross(d, up); r /= np.linalg.norm(r); u = np.cross(r, d); a = math.radians(c.get("roll", 0)); r2 = r*math.cos(a)+u*math.sin(a); u2 = -r*math.sin(a)+u*math.cos(a); return loc, np.stack([r2, u2, -d], 1), c["lens"]/36*w
@njit(parallel=True, fastmath=True, cache=True)
def _splat(z, fa, Ra, la, fb, Rb, lb, W, H):
    h, w = z.shape; s = W/w; NB = 8; bufs = np.full((NB, H, W), 1e9, np.float32); M = Rb.T@Ra; t = Rb.T@(la-lb)
    for b in prange(NB):
        for y in range(b*h//NB, (b+1)*h//NB):
            for x in range(w):
                d = min(z[y, x], 2000.); X = (x+.5-w/2)*s/fa*d; Y = -(y+.5-h/2)*s/fa*d; Z = -d
                qx = M[0, 0]*X+M[0, 1]*Y+M[0, 2]*Z+t[0]; qy = M[1, 0]*X+M[1, 1]*Y+M[1, 2]*Z+t[1]; qz = -(M[2, 0]*X+M[2, 1]*Y+M[2, 2]*Z+t[2])
                if qz < .01: continue
                u = qx/qz*fb+W/2; v = -qy/qz*fb+H/2; r = s*fb/fa*d/qz*.62+.35; x0 = int(math.floor(u-r)); x1 = int(math.floor(u+r)); y0 = int(math.floor(v-r)); y1 = int(math.floor(v+r))
                for j in range(max(0, y0), min(H-1, y1)+1):
                    for i in range(max(0, x0), min(W-1, x1)+1):
                        if qz < bufs[b, j, i]: bufs[b, j, i] = qz
    o = np.empty((H, W), np.float32)
    for j in prange(H):
        for i in range(W):
            m = 1e9
            for b in range(NB): m = min(m, bufs[b, j, i])
            o[j, i] = m
    return o
@njit(parallel=True, fastmath=True, cache=True)
def _fetch(D, c, z, e, cl, tl, fa, Ra, la, fb, Rb, lb):
    """목표 깊이 D로 역투영해 원본에서 색을 읽음. 가려졌으면 무게 0. sn: 이 자리를 깨끗하게 본 원본이 있는가"""
    H, W = D.shape; h, w = z.shape; s = w/W; o = np.zeros((H, W, 3), np.float32); wt = np.zeros((H, W), np.float32); sn = np.zeros((H, W), np.float32); M = Ra.T@Rb; t = Ra.T@(lb-la)
    for j in prange(H):
        for i in range(W):
            d = D[j, i]
            if d > 1e8: continue
            X = (i+.5-W/2)/fb*d; Y = -(j+.5-H/2)/fb*d; Z = -d; qx = M[0, 0]*X+M[0, 1]*Y+M[0, 2]*Z+t[0]; qy = M[1, 0]*X+M[1, 1]*Y+M[1, 2]*Z+t[1]; qz = -(M[2, 0]*X+M[2, 1]*Y+M[2, 2]*Z+t[2])
            if qz < .01: continue
            u = (qx/qz*fa+W/2)*s-.5; v = (-qy/qz*fa+H/2)*s-.5
            out = u < -1 or v < -1 or u > w or v > h
            u = min(max(u, 0.), w-1.001); v = min(max(v, 0.), h-1.001); x0 = int(u); y0 = int(v); a = u-x0; b = v-y0; zz = min(z[y0, x0], z[y0, x0+1], z[y0+1, x0], z[y0+1, x0+1]); zm = max(z[y0, x0], z[y0, x0+1], z[y0+1, x0], z[y0+1, x0+1]); q = tl[y0, x0]; g = 1. if (qz > zz*.985-.02-q and qz < zm*1.015+.02+q) else .004
            if qz < zm*1.015+.02+q and not out: sn[j, i] = min(cl[y0, x0], cl[y0, x0+1], cl[y0+1, x0], cl[y0+1, x0+1])
            g *= min(e[y0, x0], e[y0, x0+1], e[y0+1, x0], e[y0+1, x0+1])
            if out: g = 1e-5
            if 0 < x0 < w-2 and 0 < y0 < h-2 and g > .5:                 # 삼차 보간: 이동량에 따라 흐려졌다 선명해졌다 하지 않게
                for k in range(3):
                    v_ = 0.; lo = 1e9; hi = -1e9
                    for m in range(-1, 3):
                        by = abs(b-m); wy = (1.5*by-2.5)*by*by+1. if by < 1 else ((-.5*by+2.5)*by-4.)*by+2.; r_ = 0.
                        for n in range(-1, 3): ax = abs(a-n); wx = (1.5*ax-2.5)*ax*ax+1. if ax < 1 else ((-.5*ax+2.5)*ax-4.)*ax+2.; q_ = c[y0+m, x0+n, k]; r_ += q_*wx; lo = min(lo, q_); hi = max(hi, q_)
                        v_ += r_*wy
                    o[j, i, k] = min(max(v_, lo), hi)
            else:
                for k in range(3): o[j, i, k] = (c[y0, x0, k]*(1-a)+c[y0, x0+1, k]*a)*(1-b)+(c[y0+1, x0, k]*(1-a)+c[y0+1, x0+1, k]*a)*b
            wt[j, i] = g
    return o, wt, sn
K3 = np.ones((3, 3), np.uint8)
def lim(y, x):
    """y를 원본 x의 3x3 이웃 최소~최대 안으로 제한"""
    lo, hi = cv2.erode(x, K3), cv2.dilate(x, K3)
    if y.shape != x.shape: n = (y.shape[1], y.shape[0]); lo, hi = cv2.resize(lo, n, interpolation=cv2.INTER_NEAREST), cv2.resize(hi, n, interpolation=cv2.INTER_NEAREST)
    return cv2.min(cv2.max(y, lo), hi)
def edges(z):
    """앞 물체의 가장자리에 붙은 배경 픽셀은 색이 섞여 있으므로 무게를 낮춤"""
    m = cv2.erode(z, np.ones((5, 5), np.uint8)); return np.where(z > m*1.07+.02, .02, 1.).astype(np.float32)
def clean(z):
    """앞 물체의 색이 섞이지 않은 픽셀 = 1. 비스듬한 면(먼 눈밭)은 앞뒤로 똑같이 변하므로 가장자리로 치지 않음"""
    k = np.ones((5, 5), np.uint8); d = 1/np.maximum(z, .01); return ((edges(z) > .5) | (cv2.dilate(d, k)-d < 3*(d-cv2.erode(d, k)))).astype(np.float32)
def slope(z): return np.minimum(2*np.minimum(cv2.dilate(z, K3)-z, z-cv2.erode(z, K3)), .12*z).astype(np.float32)      # 비스듬한 면에서 허용할 깊이 오차
_dn = {}
def dense(c, z):
    """원본을 2배로 촘촘하게 해 두고 읽음: 이동량이 화소의 어디에 걸리든 선명도가 같음"""
    k = (id(c), id(z))
    if k not in _dn:
        while len(_dn) > 2: _dn.pop(next(iter(_dn)))
        h, w = z.shape; n = (w*2, h*2); near2 = lambda x: cv2.resize(x, n, interpolation=cv2.INTER_NEAREST)
        _dn[k] = (lim(cv2.resize(c, n, interpolation=cv2.INTER_LANCZOS4), c), near2(z), near2(np.where(clean(z) > .5, 1, .02).astype(np.float32)), near2(clean(z)), near2(slope(z)), c, z)
    return _dn[k][:5]
HEAL = [0]
def heal(im, D, bad, pure=True):
    """두 키프레임 모두에서 앞 물체에 가려졌던 배경: 옆의 같은 거리 배경색으로 메움 (앞 물체의 잔상이 남지 않게). 덩어리만 다룸.
    가까이에 뚜렷이 더 앞선 물체가 있을 때만 (모자 털처럼 깊이가 자잘하게 들쭉날쭉한 것은 가림이 아님). pure: 앞 물체의 색이 섞이지 않은 화소만 재료로 씀"""
    HEAL[0] = 0; b = cv2.morphologyEx((bad & (cv2.erode(D, np.ones((61, 61), np.uint8)) < D*.72)).astype(np.uint8), cv2.MORPH_OPEN, K3)
    if not b.any(): return im
    far = cv2.dilate(D, np.ones((25, 25), np.uint8)); bg = D > far*.6; bad = (cv2.dilate(b, np.ones((5, 5), np.uint8)) > 0) & bg; ok = (~bad & bg & pure).astype(np.float32); HEAL[0] = int(bad.sum()); w1 = cv2.GaussianBlur(ok, (0, 0), 6)
    f1 = cv2.GaussianBlur(im*ok[..., None], (0, 0), 6)/np.maximum(w1, 1e-4)[..., None]; k = (cv2.GaussianBlur((bad & (w1 > .01)).astype(np.float32), (0, 0), .8)*bg)[..., None]; return im*(1-k)+f1*k
def reproject(keys, cam):
    """keys: [(색, 깊이, 카메라, 무게)] -> 목표 카메라의 그림과 깊이"""
    lb, Rb, fb = cammat(cam); acc = 0; ws = 1e-9; seen = 0; Ds = []
    for c, z, k, w in keys: la, Ra, fa = cammat(k); Ds.append(_splat(z, fa, Ra, la, fb, Rb, lb, W, H))
    D = np.minimum.reduce(Ds); m = cv2.erode(D, K3); D = np.where(D > 1e8, m, D); hole = D > 1e8            # 한 픽셀짜리 틈은 옆의 표면으로, 어느 쪽에서도 못 본 구멍은 둘레의 가장 먼 것(배경)의 깊이로
    if hole.any(): f = cv2.dilate(np.where(hole, 0, D).astype(np.float32), np.ones((41, 41), np.uint8)); D = np.where(hole, np.where(f > 0, f, 1500.), D)
    D = D.astype(np.float32)
    for (c, z, k, w) in keys: la, Ra, fa = cammat(k); o, g, q = _fetch(D, *dense(c, z), fa, Ra, la, fb, Rb, lb); seen = np.maximum(seen, q); g = cv2.GaussianBlur(g, (0, 0), .8)*w+1e-7; acc = acc+o*g[..., None]; ws = ws+g
    bad = hole | ((seen < .5) & (cv2.erode(clean(D), np.ones((7, 7), np.uint8)) > .5))      # 뒤쪽: 앞 물체의 색이 섞인 픽셀밖에 못 구했는데 지금은 앞 물체 옆이 아닌 곳
    return heal((acc/ws[..., None]).astype(np.float32), D, bad, seen > .5), D
def up(x): return lim(cv2.resize(x, (W, H), interpolation=cv2.INTER_CUBIC), x) if x.shape[:2] != (H, W) else x
def sharp(x, k=.35, s=1.1): x = x.astype(np.float32); return lim(x+(x-cv2.GaussianBlur(x, (0, 0), s))*k, x)
_dis = None; _fl = {}
def rigid(z, ca, cb, h, w):
    """멈춰 있는 물체가 카메라 이동만으로 화면에서 움직이는 양 (h x w 화소 단위). z: ca에서 본 깊이"""
    la, Ra, f = cammat(ca, w, h); lb, Rb, fb = cammat(cb, w, h); z = cv2.resize(z, (w, h), interpolation=cv2.INTER_NEAREST); z = np.clip(z, .05, 2000.).astype(np.float32); y, x = np.mgrid[0:h, 0:w].astype(np.float32); X = (x+.5-w/2)/f*z; Y = -(y+.5-h/2)/f*z; M = (Rb.T@Ra).astype(np.float32); t = (Rb.T@(la-lb)).astype(np.float32); q = [M[i, 0]*X+M[i, 1]*Y-M[i, 2]*z+t[i] for i in range(3)]; d = np.maximum(-q[2], .02); return np.stack([q[0]/d*fb+w/2-x-.5, -q[1]/d*fb+h/2-y-.5], -1).astype(np.float32)
def flowmix(a, b, t, ea=1., za=None, zb=None, ca=None, cb=None):
    """두 렌더 사이를 잇기 (12 -> 24fps). 움직임 후보 넷(광류를 앞으로 잰 것, 거꾸로 잰 것, 카메라만 움직였을 때의 이동 둘) 가운데 두 그림의 색이 실제로 맞는 것을 화소마다 골라 씀.
    광류 하나만 믿으면 빛이 지나가는 곳이나 어두운 곳에서 엉뚱한 조각을 끌어와 한 프레임씩 튀어나옴"""
    global _dis
    if _dis is None: _dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    h, w = a.shape[0]//2, a.shape[1]//2; k = (id(a), id(b))
    if k not in _fl:
        _fl.clear(); g = lambda x: np.clip(look.tone(x*ea), 0, 1).astype(np.float32)**.45; ta, tb = [cv2.resize(g(x), (w, h), interpolation=cv2.INTER_AREA) for x in (a, b)]; A, B = [(x.mean(2)*255).astype(np.uint8) for x in (ta, tb)]; rg = za is not None and ca is not None
        near = lambda z: cv2.resize(z, (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float32); zr = np.zeros((h, w, 2), np.float32); _fl[k] = (a, b, ta, tb, _dis.calc(A, B, None), _dis.calc(B, A, None), rigid(za, ca, cb, h, w) if rg else zr, rigid(zb, cb, ca, h, w) if rg else zr, near(za) if rg else None, near(zb) if rg else None)
    _, _, ta, tb, f, f2, r, r2, da, db = _fl[k]; y, x = np.mgrid[0:h, 0:w].astype(np.float32); rm = lambda im, v, s: cv2.remap(im, x+v[..., 0]*s, y+v[..., 1]*s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    def at(v, s):
        u = v
        for _ in range(3): u = rm(v, u, -s)                                             # 시각 t에 이 자리에 와 있는 화소의 움직임
        return u
    V = [at(f, t), -at(f2, 1-t), at(r, t), -at(r2, 1-t)]; E = []; S_ = []
    for v in V:
        d = np.abs(rm(ta, v, -t)-rm(tb, v, 1-t)).mean(2); E.append(cv2.boxFilter(d, -1, (7, 7)))
        if da is not None: p, q = [cv2.remap(z_, x+v[..., 0]*s, y+v[..., 1]*s, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE) for z_, s in ((da, -t), (db, 1-t))]; S_.append(np.where(p > q*1.12+.03, 1., np.where(q > p*1.12+.03, -1., 0.)).astype(np.float32))       # +1: a쪽이 더 멀리 있음 (b에서는 앞 물체가 가림)
    E = np.stack(E); m = E.min(0); Wt = np.exp(-(E-m)/.010); Wt /= Wt.sum(0); W2, H2 = a.shape[1], a.shape[0]; Y, X = np.mgrid[0:H2, 0:W2].astype(np.float32); up2 = lambda q: cv2.resize(q, (W2, H2), interpolation=cv2.INTER_LINEAR); o = 0
    for i, v in enumerate(V):
        wi = cv2.GaussianBlur(Wt[i], (0, 0), 1.); wa = np.full((h, w), 1-t, np.float32)
        if wi.max() < .02: continue
        if S_: n = np.clip((E[i]-.035)/.06, 0, 1); wa = wa*(1-n*np.abs(S_[i]))+n*(S_[i] > 0); wa = cv2.GaussianBlur(wa.astype(np.float32), (0, 0), 1.2)      # 어느 쪽으로도 색이 안 맞으면 한쪽에서만 보이는 배경: 멀리 있는 쪽의 색만 씀
        v = up2(v)*2; pa = cv2.remap(a, X-v[..., 0]*t, Y-v[..., 1]*t, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); pb = cv2.remap(b, X+v[..., 0]*(1-t), Y+v[..., 1]*(1-t), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); wa = up2(wa)[..., None]; o = o+(pa*wa+pb*(1-wa))*up2(wi)[..., None]
    return sharp(np.maximum(o, 0), .17, 1.1)
# ------------------------------------------------------------ 공기 중의 빛
@njit(parallel=True, fastmath=True, cache=True)
def _beam(D, f, R, l, P, A, cos0, cos1, g, n, far):
    h, w = D.shape; o = np.zeros((h, w), np.float32)
    for j in prange(h):
        for i in range(w):
            x = (i+.5-w/2)/f; y = -(j+.5-h/2)/f; dx = R[0, 0]*x+R[0, 1]*y-R[0, 2]; dy = R[1, 0]*x+R[1, 1]*y-R[1, 2]; dz = R[2, 0]*x+R[2, 1]*y-R[2, 2]; ln = math.sqrt(x*x+y*y+1); L = min(D[j, i]*ln, far); dx /= ln; dy /= ln; dz /= ln
            bx = P[0]-l[0]; by = P[1]-l[1]; bz = P[2]-l[2]; tc = bx*dx+by*dy+bz*dz; dm = math.sqrt(max(1e-6, bx*bx+by*by+bz*bz-tc*tc)); a0 = math.atan2(-tc, dm); a1 = math.atan2(L-tc, dm); s = 0.
            for k in range(n):
                th = a0+(a1-a0)*(k+.5)/n; t = tc+dm*math.tan(th); px = l[0]+dx*t-P[0]; py = l[1]+dy*t-P[1]; pz = l[2]+dz*t-P[2]; r = math.sqrt(px*px+py*py+pz*pz)+1e-6; c = (px*A[0]+py*A[1]+pz*A[2])/r; q = min(max((c-cos1)/(cos0-cos1), 0.), 1.); s += q*q*(3-2*q)
            o[j, i] = s/n*(a1-a0)/dm*g
    return o
def beam(D, cam, P, A=None, inner=10, outer=20, k=.02, col=(1, 1, 1), far=60., n=20):
    """점광원/스폿의 산란광(등간격 각 적분). D: 화면 깊이"""
    h, w = D.shape; q = 1
    if w > 1000: q = max(1, round(w/960)); h, w = h//q, w//q
    d = (D if q == 1 else cv2.resize(D, (w, h), interpolation=cv2.INTER_NEAREST)).astype(np.float64); l, R, f = cammat(cam); A = np.array([0, 0, -1.]) if A is None else np.asarray(A, float)/np.linalg.norm(A); c0, c1 = (math.cos(math.radians(inner)), math.cos(math.radians(outer))) if inner is not None else (-1., -1.5); b = _beam(d, f/W*w, R, l, np.asarray(P, float), A, c0, c1, k, n, far); b = cv2.GaussianBlur(b, (0, 0), .95); b = cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC); b = np.maximum(b, 0); return b[..., None]*np.array(col, np.float32)
_nz = {}
def noise2(seed, s, h=512, w=512):
    if (seed, s) not in _nz: x = np.random.default_rng(seed).standard_normal((h, w)).astype(np.float32); x = cv2.GaussianBlur(np.tile(x, (3, 3)), (0, 0), s)[h:2*h, w:2*w]; _nz[(seed, s)] = x/x.std()
    return _nz[(seed, s)]
def tex(seed, s, X, Y): n = noise2(seed, s); return cv2.remap(n, (X % 512).astype(np.float32), (Y % 512).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
def breath(im, t, puffs, x, y, scale, dr=(.5, -.35), col=(.5, .55, .62), k=.35, D=None, d=0., nz=.34):
    """입김. puffs: 내쉬는 시각들, (x, y) 화면 좌표(0~1), scale: 폭(px), d: 입까지의 거리 (그보다 앞에 있는 것에는 가려짐)"""
    for i, p in enumerate(puffs):
        a = (t-p)/2.2
        if not 0 < a < 1: continue
        cx = x*W+dr[0]*scale*(1.6*a**.6); cy = y*H+dr[1]*scale*(1.5*a**.8); r = scale*(.10+.75*a**.65); x0, x1, y0, y1 = [int(q) for q in (max(0, cx-2.4*r), min(W, cx+2.4*r), max(0, cy-2*r), min(H, cy+2*r))]
        if x1-x0 < 4 or y1-y0 < 4: continue
        Y, X = np.mgrid[y0:y1, x0:x1].astype(np.float32); u = (X-cx)/r; v = (Y-cy)/r*1.35; n = tex(20+i, 14, u*70+i*99-a*40, v*70+a*70)+.6*tex(30+i, 5, u*70-a*60, v*70+a*90); m = np.clip(1-(u*u+v*v)*.42+n*nz*(.4+a), 0, 1)**1.8*min(1, a/.10)*(1-a)**1.4*k; m = m if D is None else m*cv2.GaussianBlur(np.clip((D[y0:y1, x0:x1]-d+.16)/.05, 0, 1).astype(np.float32), (0, 0), 1.); im[y0:y1, x0:x1] = im[y0:y1, x0:x1]*(1-m[..., None]*.35)+m[..., None]*np.array(col, np.float32)
    return im
def blizzard(im, D, cam, t, n=9000, wind=(3.2, -.6, -1.1), k=1., seed=0, lights=(), box=14., amb=(.05, .06, .08), size=.010, dt=.021):
    """3차원 눈송이: 바람에 날리며 카메라 주변을 채움. 등불 가까이에서 밝아짐"""
    l, R, f = cammat(cam); rng = np.random.default_rng(seed); P0 = rng.uniform(0, 2*box, (n, 3)); ph = rng.uniform(0, 6.28, (n, 2)); sp = rng.uniform(.75, 1.25, n)
    def at(t): q = P0+np.array(wind)*(t*sp)[:, None]+np.stack([.25*np.sin(t*1.7+ph[:, 0]), .2*np.sin(t*1.3+ph[:, 1]), .15*np.sin(t*2.1+ph[:, 0])], 1); return (q-l+box) % (2*box)-box
    a = at(np.float64(t)); b = a+np.array(wind)*dt*sp[:, None]; ca, cb = a@R, b@R; za, zb = -ca[:, 2], -cb[:, 2]; ok = (za > .35) & (zb > .3); lay = np.zeros((H, W, 3), np.float32); ua, va, ub, vb = [q[ok] for q in (ca[:, 0]/za*f+W/2, -ca[:, 1]/za*f+H/2, cb[:, 0]/zb*f+W/2, -cb[:, 1]/zb*f+H/2)]; z = za[ok]; wp = a[ok]+l; rad = np.maximum(size*f/z, .5); e = np.array(amb)[None]*np.ones((len(z), 1))
    for Pl, col, I in lights: d2 = ((wp-np.array(Pl))**2).sum(1)+.15; e = e+np.array(col)[None]*(I/d2)[:, None]
    fade = np.clip(1-z/box, 0, 1)**.7*np.clip((z-.35)/.8, 0, 1); inn = (ua > -60) & (ua < W+60) & (va > -60) & (va < H+60); xi = np.clip(ua.astype(int), 0, W-1); yi = np.clip(va.astype(int), 0, H-1); vis = inn & (z < D[yi, xi])
    B = ((1.1, .6), (2.4, 1.4), (5., 2.9), (11., 6.), (1e9, 12.)); lays = [None]*len(B)       # 크기별로 나눠 그리고 그만큼 흐림: 가까운 눈일수록 초점이 나가 부드러움
    for i in np.nonzero(vis)[0]:
        r = rad[i]; L = math.hypot(ub[i]-ua[i], vb[i]-va[i]); q = next(j for j, b in enumerate(B) if r <= b[0]); sg = B[q][1]; th = max(1, int(round(1.25*min(r, 15)))); al = fade[i]*min(1., 2*r/(2*r+L)*1.9)*min(1, r*r*2.2)*(1. if q < 2 else (3./(r+1))**.6)*(1.35 if q else 1.2)
        if lays[q] is None: lays[q] = np.zeros((H, W, 3), np.float32)
        cv2.line(lays[q], (int(ua[i]*8), int(va[i]*8)), (int(ub[i]*8), int(vb[i]*8)), (e[i]*al*k).tolist(), th, cv2.LINE_AA, 3)
    for (_, sg), a in zip(B, lays):
        if a is not None: lay = lay+cv2.GaussianBlur(a, (0, 0), sg)
    return im+lay
def shake(im, t, amp=2.2, seed=0, rot=.0010, zoom=1.012, f=1.):
    s = lambda a, b: math.sin(t*a*f+seed*1.7+b); dx = amp*(s(2.1, 0)+.6*s(3.7, 1)+.3*s(7.9, 2)); dy = amp*(.8*s(1.7, 3)+.6*s(4.3, 4)+.35*s(8.7, 5)); M = cv2.getRotationMatrix2D((W/2, H/2), math.degrees(rot*(s(1.3, 6)+.5*s(2.9, 7))), zoom); M[0, 2] += dx; M[1, 2] += dy; return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
# ------------------------------------------------------------ 창유리
GLASS = (1.10, 2.30, .92, 1.92, -.025)      # 유리의 자리: x 범위, z 범위, y
@njit(parallel=True, fastmath=True, cache=True)
def _borrow(c, z, bad, r):
    """표시된 화소의 깊이를, 둘레에서 색이 가장 비슷한 성한 화소의 깊이로 바꿈 (깃대는 깃대끼리, 눈은 눈끼리)"""
    h, w = z.shape; o = z.copy()
    for j in prange(h):
        for i in range(w):
            if not bad[j, i]: continue
            b = 1e9
            for y in range(max(0, j-r), min(h, j+r+1)):
                for x in range(max(0, i-r), min(w, i+r+1)):
                    if bad[y, x]: continue
                    q = .03*((y-j)**2+(x-i)**2)**.5
                    for k in range(3): q += abs(math.log((c[j, i, k]+1e-4)/(c[y, x, k]+1e-4)))
                    if q < b: b = q; o[j, i] = z[y, x]
    return o
def unglass(c, z, cam):
    """창유리 너머의 깊이에는 유리에 비친 만큼 유리까지의 거리가 점점이 섞여 있음 (그대로 재투영하면 깃발 가장자리가 지글거림). 골라내서 메움"""
    h, w = z.shape; l, R, f = cammat(cam, w, h); X = (np.arange(w)+.5-w/2)[None]/f; Y = -(np.arange(h)+.5-h/2)[:, None]/f; dy = R[1, 0]*X+R[1, 1]*Y-R[1, 2]
    with np.errstate(divide="ignore", invalid="ignore"): g = (GLASS[4]-l[1])/dy
    x = l[0]+g*(R[0, 0]*X+R[0, 1]*Y-R[0, 2]); y = l[2]+g*(R[2, 0]*X+R[2, 1]*Y-R[2, 2]); on = (g > .05) & (x > GLASS[0]) & (x < GLASS[1]) & (y > GLASS[2]) & (y < GLASS[3])
    if on.sum() < 400: return z
    box = lambda m: cv2.boxFilter(m.astype(np.float32), -1, (7, 7)); at = on & (np.abs(z-g) < .02*g+.012); bad = at & (box(at) < .62); front = on & (z < g*.93); bad |= front & (box(front) < .5)      # 유리의 점, 그리고 초점이 나간 앞 물체(머리)의 번진 점
    return _borrow(c.astype(np.float32), z.astype(np.float32), bad, 5) if bad.sum() > 50 else z
def grow(z, cam):
    """초점이 나간 앞 물체(카메라 바로 앞의 머리)는 번진 테두리까지 그 물체로 침. 번진 한가운데서 앞뒤가 갈라지면 테두리가 계단지게 잘려 보임"""
    s = cam.get("dof"); s = s if s is None or np.isscalar(s) else float(np.linalg.norm(np.array(s)-np.array(cam["loc"])))
    if not s: return z
    f = cam["lens"]/1000; r = f*f/(cam.get("fstop", 4.)*(s-f))/.036*z.shape[1]*np.abs(z-s)/np.maximum(z, .05)/2; front = (z < .6*s) & (r > 3.); solid = cv2.boxFilter(front.astype(np.float32), -1, (7, 7)) >= .5
    if solid.mean() < 1e-3: return z
    n = int(math.ceil(min(24, np.percentile(r[solid], 90))))+3; m = cv2.erode(np.where(solid, z, 1e9).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*n+1, 2*n+1))); return np.where((m < 1e8) & (z > m*1.1), m, z).astype(np.float32)
# ------------------------------------------------------------ 샷 하나
class Shot:
    def __init__(s, name): s.n = name; s.d = f"{RD}/{name}"; s.m = json.load(open(f"{s.d}/meta.json")); s.c = {}; s.a = {}; s.h = {}; s.N = s.m["frames"]
    def img(s, k, z=True):
        if k not in s.c:
            if len(s.c) > 3: s.c.pop(next(iter(s.c)))
            s.c[k] = look.read(f"{s.d}/{k:04d}.exr", True) if s.m.get("z", True) else (look.read(f"{s.d}/{k:04d}.exr"), None)
            if s.c[k][1] is not None: s.c[k] = (s.c[k][0], unglass(*s.c[k], s.cam(k)))
        return s.c[k]
    def cam(s, i): return s.m["cams"][min(i, len(s.m["cams"])-1)]
    def fx(s, i): F = s.m.get("fx") or [{}]; return F[min(i, len(F)-1)] or {}
    def lit(s, k, i=None):
        """키프레임 그림 + 공기 (움직임을 잇기 전에 입혀야 가장자리가 맞음)"""
        i = k if i is None else i
        if (k, i) not in s.a:
            if len(s.a) > 2: s.a.pop(next(iter(s.a)))
            im, D = s.img(k); s.a[(k, i)] = air(up(im), D, s.cam(i), s.fx(i)) if s.fx(i) else up(im)
        return s.a[(k, i)]
    def hazed(s, k):
        """키프레임의 색(안개 포함)과 깊이"""
        if k not in s.h:
            if len(s.h) > 2: s.h.pop(next(iter(s.h)))
            c, z = s.img(k); s.h[k] = (haze(c, z, s.fx(k)), grow(z, s.cam(k)))
        return s.h[k]
    def frame(s, i):
        """i번째 24fps 프레임의 선형 그림 (효과 포함)"""
        ks = s.m["keys"]; mode = s.m["mode"]
        if mode == "loop": k = i % len(ks); return fly(s.lit(k).copy(), s.img(k)[1], s.cam(i), s.fx(i), i/FPS)
        j = max(0, int(np.searchsorted(ks, i, "right"))-1); a = ks[j]; b = ks[min(j+1, len(ks)-1)]; t = 0 if b == a else (i-a)/(b-a); cut = b in s.m.get("cuts", [])
        if mode == "states": return fly(s.lit(a).copy(), s.img(a)[1], s.cam(i), s.fx(i), i/FPS)
        if mode == "keys":
            A = s.hazed(a); ks_ = [(A[0], A[1], s.cam(a), 1-t+1e-3)]
            if b != a and not cut and t > 0: B = s.hazed(b); ks_.append((B[0], B[1], s.cam(b), t+1e-3))
            im, D = reproject(ks_, s.cam(i)); im = sharp(im, .25, 1.1); return fly(beams(im, D, s.cam(i), s.fx(i)), D, s.cam(i), s.fx(i), i/FPS)
        if any(f0 <= a and b <= f1+1 for f0, f1 in s.m.get("rep", [])):          # 물체가 멈춘 구간: 카메라만 움직이므로 깊이 재투영
            A = s.hazed(a); B = s.hazed(b); im, D = reproject([(A[0], A[1], s.cam(a), 1-t+1e-3), (B[0], B[1], s.cam(b), t+1e-3)], s.cam(i)); im = sharp(im, .25, 1.1); return fly(beams(im, D, s.cam(i), s.fx(i)), D, s.cam(i), s.fx(i), i/FPS)
        im = s.lit(a); D = s.img(a)[1]
        if t > 0 and not cut: im = flowmix(im, s.lit(b), t, s.m.get("ea", 1.), D, s.img(b)[1], s.cam(a), s.cam(b)) if s.m.get("flow", True) else im*(1-t)+s.lit(b)*t
        return fly(im.copy(), D, s.cam(i), s.fx(i), i/FPS)
def proj(cam, p):
    """세계 좌표 -> 화면 (0~1, 0~1, 거리)"""
    l, R, f = cammat(cam); q = R.T@(np.asarray(p, float)-l); d = -q[2]; return (q[0]/d*f/W+.5, .5-q[1]/d*f/H, d) if d > .05 else (-9, -9, d)
def haze(im, D, fx):
    """거리 안개. 키프레임 그대로의 색과 깊이에 입힘 (재투영한 뒤에 입히면 가장자리에 안개 없는 화소가 남아 검은 테두리가 생김)"""
    im = np.nan_to_num(im).astype(np.float32)
    if "haze" not in fx: return im
    col, st, be, mx = fx["haze"]; K = np.ones((3, 3), np.uint8); Dh = cv2.erode(cv2.dilate(D, K), K); Dh = np.where(Dh > 60, 80, Dh).astype(np.float32); a = (mx*(1-np.exp(-np.maximum(0, Dh-st)/be))).astype(np.float32); a = cv2.GaussianBlur(a, (0, 0), .8)
    md = cv2.medianBlur(a, 5); q = np.clip(cv2.GaussianBlur(np.abs(a-md), (0, 0), 4)*12-.12, 0, 1)      # 초점이 나간 가장자리에서는 깊이가 화소마다 제멋대로라 뭉개서 씀
    if q.max() > .05: q = cv2.GaussianBlur(cv2.dilate(np.clip(q*4, 0, 1), np.ones((21, 21), np.uint8)), (0, 0), 4); a = a*(1-q)+cv2.GaussianBlur(cv2.medianBlur(md, 5), (0, 0), 5)*q
    if a.shape != im.shape[:2]: a = np.clip(cv2.resize(a, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_CUBIC), 0, 1)
    a = a[..., None]; return im*(1-a)+np.array(col, np.float32)*a
def near(im, D, d, s):
    """d(m)보다 가까운 전경을 더 흐리게 (앞을 가리는 나무 뒤에 숨어 보는 느낌). 화소 하나 굵기의 잔가지도 빠지지 않게 깊이를 뭉개지 않고 넓혀서 씀"""
    m = (D < d).astype(np.uint8); m = cv2.resize(m, (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST); m = cv2.dilate(m, np.ones((7, 7), np.uint8)).astype(np.float32); G = lambda x: cv2.GaussianBlur(x, (0, 0), s); b = im*(1-m)[..., None]; w = G(1-m); al = G(m); k = np.clip(al*7-.05, 0, 1)[..., None]; bg = im*(1-k)+G(b)/np.maximum(w, 1e-3)[..., None]*k; fg = G(im*m[..., None])/np.maximum(al, 1e-3)[..., None]; al = al[..., None]; return bg*(1-al)+fg*al
def beams(im, D, cam, fx):
    for b in fx.get("beam", []): im = im+beam(D, cam, b["P"], b.get("A"), b.get("inner", 8), b.get("outer", 14), b.get("k", .002), b.get("col", (1, .88, .66)), b.get("far", 40.))
    return im
def air(im, D, cam, fx):
    """공기: 거리 안개와 빛줄기. D는 렌더 해상도 그대로 (물체 가장자리가 계단지지 않게)"""
    im = beams(haze(im, D, fx), D, cam, fx)
    for d, k in fx.get("near", ()): im = near(im, D, d, k)
    return im
def fly(im, D, cam, fx, t):
    """입김과 눈보라 (24fps로 움직이는 것)"""
    if fx.get("breath") and D.shape != (H, W): D = cv2.resize(D, (W, H), interpolation=cv2.INTER_NEAREST)
    for b in fx.get("breath", []):
        x, y, d = proj(cam, b["p"])
        if d > .05: im = breath(im, t, b["puffs"], x, y, b.get("size", .30)/d*cam["lens"]/36*W, tuple(b.get("dr", (.5, -.35))), tuple(b.get("col", (.05, .055, .062))), b.get("k", .35), D, d, b.get("nz", .34))
    if "snow" in fx: im = blizzard(im, D if D.shape == (H, W) else cv2.resize(D, (W, H), interpolation=cv2.INTER_NEAREST), cam, t, **{k: (tuple(v) if isinstance(v, list) and k != "lights" else v) for k, v in fx["snow"].items()})
    return im
def effects(im, D, cam, fx, t): return fly(air(im, D, cam, fx), D, cam, fx, t)
def writer(path, crf=12): return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
