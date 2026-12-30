"""작은 소프트웨어 렌더러: 눈 지형 + SDF 인물/기계 + 나무 스프라이트 + 등불 안개 + 눈발.
좌표계: x 오른쪽, y 위, z 앞. 카메라는 '시프트 렌즈'(수직선이 항상 수직)라 모든 요소가 같은 투영을 쓴다.
"""
import math, os
import numpy as np, cv2
from numba import njit

cv2.setNumThreads(1)
F = np.float32
FM = dict(fastmath=True, cache=True, nogil=True, error_model="numpy")

# ------------------------------------------------------------------ noise
@njit(**FM)
def h2(ix, iz):
    n = (ix * 374761393 + iz * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = n ^ (n >> 16)
    return n / 4294967296.0

@njit(**FM)
def noised(x, z):
    ix = math.floor(x); iz = math.floor(z); fx = x - ix; fz = z - iz
    ix = int(ix); iz = int(iz)
    u = fx*fx*fx*(fx*(fx*6-15)+10); v = fz*fz*fz*(fz*(fz*6-15)+10)
    du = 30*fx*fx*(fx*(fx-2)+1); dv = 30*fz*fz*(fz*(fz-2)+1)
    a = h2(ix, iz); b = h2(ix+1, iz); c = h2(ix, iz+1); d = h2(ix+1, iz+1)
    k1 = b-a; k2 = c-a; k4 = a-b-c+d
    return -1+2*(a+k1*u+k2*v+k4*u*v), 2*du*(k1+k4*v), 2*dv*(k2+k4*u)

@njit(**FM)
def eroded(x, z, octv):
    a = 0.0; b = 1.0; dx = 0.0; dz = 0.0
    for i in range(octv):
        n, nx, nz = noised(x, z)
        dx += nx; dz += nz
        a += b*n/(1+dx*dx+dz*dz)
        b *= 0.5
        x, z = 1.6*x-1.2*z+17.3, 1.2*x+1.6*z-9.1
    return a

@njit(**FM)
def fbm(x, z, octv):
    a = 0.0; b = 0.5
    for i in range(octv):
        n, _, _ = noised(x, z)
        a += b*n; b *= 0.5
        x, z = 1.6*x-1.2*z+7.3, 1.2*x+1.6*z+3.7
    return a

def tile(n, beta, seed, lo=1, hi=None, aniso=1.0):
    rng = np.random.default_rng(seed); w = np.fft.rfft2(rng.standard_normal((n, n)))
    fy = np.fft.fftfreq(n)*n; fx = np.fft.rfftfreq(n)*n
    r = np.hypot(fy[:, None], fx[None]*aniso); r[0, 0] = 1
    a = r**(-beta/2); a[r < lo] = 0; a[0, 0] = 0
    if hi: a = a*np.exp(-(r/hi)**2)
    t = np.fft.irfft2(w*a, (n, n)); t -= t.mean()
    return (t/t.std()).astype(F)

TN = 1024
TD = tile(TN, 3.3, 5, lo=2, aniso=1.9)                        # 눈 결
TGX = ((np.roll(TD, -1, 1)-np.roll(TD, 1, 1))/2).astype(F)
TGZ = ((np.roll(TD, -1, 0)-np.roll(TD, 1, 0))/2).astype(F)
CL = tile(TN, 3.4, 11, lo=2)                                   # 구름/안개
CL = (0.5+0.5*np.tanh(CL*0.8)).astype(F)

@njit(**FM)
def tsamp(T, u, v):
    n = T.shape[0]
    u = u*n; v = v*n
    iu = math.floor(u); iv = math.floor(v); fu = u-iu; fv = v-iv
    a = int(iu) & (n-1); b = int(iv) & (n-1); a1 = (a+1) & (n-1); b1 = (b+1) & (n-1)
    return (T[b, a]*(1-fu)+T[b, a1]*fu)*(1-fv)+(T[b1, a]*(1-fu)+T[b1, a1]*fu)*fv

@njit(**FM)
def ss(a, b, x):
    t = (x-a)/(b-a)
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t*t*(3-2*t)

# ------------------------------------------------------------------ terrain maps
# M = (H, GX, GZ, SH, MK) ; meta = [cs, ox, oz]  (H[iz,ix])
@njit(**FM)
def bil(A, m, x, z):
    n = A.shape[0]
    u = (x-m[1])/m[0]; v = (z-m[2])/m[0]
    u = 0.0 if u < 0 else (n-1.001 if u > n-1.001 else u)
    v = 0.0 if v < 0 else (n-1.001 if v > n-1.001 else v)
    i = int(u); j = int(v); fu = u-i; fv = v-j
    return (A[j, i]*(1-fu)+A[j, i+1]*fu)*(1-fv)+(A[j+1, i]*(1-fu)+A[j+1, i+1]*fu)*fv

@njit(**FM)
def inside(A, m, x, z):
    n = A.shape[0]
    u = (x-m[1])/m[0]; v = (z-m[2])/m[0]
    return u > 1 and v > 1 and u < n-2 and v < n-2

@njit(**FM)
def moon_shadow(H, cs, lx, ly, lz, soft):
    n = H.shape[0]; S = np.ones((n, n), np.float32)
    hl = math.sqrt(lx*lx+lz*lz)+1e-6
    ux = lx/hl; uz = lz/hl; sl = ly/hl
    for j in range(n):
        for i in range(n):
            h0 = H[j, i]; v = 1.0; d = 1.5
            while d < 220:
                a = i+ux*d; b = j+uz*d
                if a < 0 or b < 0 or a > n-2 or b > n-2: break
                ia = int(a); ib = int(b); fa = a-ia; fb = b-ib
                h = (H[ib, ia]*(1-fa)+H[ib, ia+1]*fa)*(1-fb)+(H[ib+1, ia]*(1-fa)+H[ib+1, ia+1]*fa)*fb
                c = (h0+sl*d*cs-h)/(d*cs)
                w = 0.5+c/soft
                if w < v:
                    v = w
                    if v <= 0: v = 0.0; break
                d *= 1.09; d += 0.4
            S[j, i] = v*v*(3-2*v)
    return S

def make_map(H, cs, ox, oz, sun, mask=None, soft=0.10):
    H = H.astype(F)
    gx = np.gradient(H, cs, axis=1).astype(F); gz = np.gradient(H, cs, axis=0).astype(F)
    sh = moon_shadow(H, cs, *map(float, sun), soft)
    mk = np.zeros_like(H) if mask is None else mask.astype(F)
    return dict(H=H, GX=gx, GZ=gz, SH=sh, MK=mk, m=np.array([cs, ox, oz], np.float64))

@njit(**FM)
def height(x, z, H, m, HF, mf):
    if inside(H, m, x, z): return bil(H, m, x, z)
    return bil(HF, mf, x, z)

# cam = [x,y,z, fx,fz, rx,rz, f, horizon_y, W, Ht]
def camera(pos, yaw, f, hy, W, Ht):
    s, c = math.sin(yaw), math.cos(yaw)
    return np.array([pos[0], pos[1], pos[2], s, c, c, -s, f, hy, W, Ht], np.float64)

@njit(**FM)
def march(cam, H, m, HF, mf, TDt, damp, T, COV, tmax, step):
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]; cy = cam[1]
    for i in range(W):
        u = (i+0.5-W/2)/f
        dx = cam[3]+cam[5]*u; dz = cam[4]+cam[6]*u
        yb = float(Ht); t = 0.22
        x = cam[0]+dx*t; z = cam[2]+dz*t
        h = height(x, z, H, m, HF, mf)+damp*tsamp(TDt, x/40, z/40)
        yp = hy-(h-cy)*f/t; tp = t; hid = False
        while t < tmax and yb > 0:
            t += t*step+0.004
            x = cam[0]+dx*t; z = cam[2]+dz*t
            h = height(x, z, H, m, HF, mf)
            if t < 400: h += damp*tsamp(TDt, x/40, z/40)
            ys = hy-(h-cy)*f/t
            if ys < yb:
                r1 = int(math.floor(yb)) if yb < Ht else Ht-1
                if hid and yb < Ht:
                    COV[r1, i] = 1-(yb-math.floor(yb)); r1 -= 1
                r0 = int(math.floor(ys)); r0 = 0 if r0 < 0 else r0
                dy = ys-yp
                for r in range(r1, r0-1, -1):
                    s = (r+0.5-yp)/dy if dy < -1e-6 else 1.0
                    s = 0.0 if s < 0 else (1.0 if s > 1 else s)
                    T[r, i] = 1/(1/tp+(1/t-1/tp)*s)
                yb = ys; hid = False
            else:
                hid = True
            yp = ys; tp = t
        if yb > 0 and yb < Ht:
            r1 = int(math.floor(yb)); COV[r1, i] = 1-(yb-math.floor(yb))

@njit(**FM)
def plane_depth(cam, T, y0):
    """평평한 지면(근접/클로즈업용)."""
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    for r in range(Ht):
        v = (r+0.5-hy)/f
        if v > 1e-4:
            t = (cam[1]-y0)/v
            for i in range(W): T[r, i] = t

# ------------------------------------------------------------------ sky / fog
# E(env): see env()
@njit(**FM)
def sky(dx, dy, dz, E, CLt, px):
    L = math.sqrt(dx*dx+dy*dy+dz*dz); dx /= L; dy /= L; dz /= L
    e = dy if dy > 0 else 0.0
    g = math.exp(-e*E[31])
    r = E[6]+(E[9]-E[6])*g; gg = E[7]+(E[10]-E[7])*g; b = E[8]+(E[11]-E[8])*g
    c = dx*E[0]+dy*E[1]+dz*E[2]
    vis = 1.0
    if E[20] > 0 and dy > -0.02:
        q = 1/(dy+0.13)
        u = dx*q*0.10+E[23]*0.0016; v = dz*q*0.10+E[23]*0.0006
        n = 0.62*tsamp(CLt, u, v)+0.38*tsamp(CLt, u*3.1+.3, v*3.1+.7)
        cov = ss(1-E[20], 1-E[20]+0.42, n)*ss(-0.02, 0.10, dy)
        lit = 0.55+0.9*n
        if c > 0: lit += 2.2*E[27]*c**12
        r += (E[28]*lit-r)*cov; gg += (E[29]*lit-gg)*cov; b += (E[30]*lit-b)*cov
        vis = 1-cov*0.94
    if c > 0:
        k = E[27]*(0.10*c**6+0.55*c**60+0.9*c**700)*(0.35+0.65*vis)
        r += E[3]*k; gg += E[4]*k; b += E[5]*k
        if E[22] > 0:
            a = math.acos(min(1.0, c)); R = E[21]
            if a < R*1.2:
                d = 1-ss(R-abs(px)*1.2, R+abs(px)*1.2, a)
                mt = 0.72+0.5*tsamp(CLt, (dx-E[0])*2.2+.31, (dy-E[1])*2.2+.62)
                r += E[22]*d*mt*vis; gg += E[22]*d*mt*vis*0.97; b += E[22]*d*mt*vis*0.92
    if E[19] > 0 and dy > 0 and px > 0:
        K = 74.0
        az = math.atan2(dx, dz)*K*math.sqrt(1-dy*dy); el = math.asin(dy)*K
        ia = int(math.floor(az)); ie = int(math.floor(el))
        q = h2(ia+911, ie+77)
        if q > 0.80:
            sx = ia+0.2+0.6*h2(ia+5, ie+31); sy = ie+0.2+0.6*h2(ia+71, ie+3)
            d2 = ((az-sx)**2+(el-sy)**2)/(px*K*0.75)**2
            if d2 < 9:
                w = h2(ia+17, ie+9)
                s = E[19]*(0.12+2.2*w**9)*math.exp(-d2)*vis*ss(0, 0.12, dy)
                s *= 0.8+0.2*math.sin(E[23]*(2+5*w)+40*w)
                r += s*(0.85+0.3*q-0.2); gg += s*0.92; b += s*1.08
    return r, gg, b

@njit(**FM)
def fogf(E, cy, dyl, dist, x, z, CLt):
    """투과율. dyl = 방향의 y성분*거리."""
    od = E[15]*dist
    if E[18] > 0:
        a = -(cy-E[16])/E[17]
        if a > 12: a = 12.0
        k = dyl/E[17]
        if abs(k) < 1e-3: q = 1-k/2
        elif k < -14: q = (math.exp(14.0)-1)/14.0
        else: q = (1-math.exp(-k))/k
        w = 0.45+1.1*tsamp(CLt, x*0.00042+E[23]*0.0009, z*0.00042)
        od += E[18]*math.exp(a)*q*dist*w
    return math.exp(-od) if od < 40 else 0.0

# ------------------------------------------------------------------ lamps
# L: 0-2 pos,3-5 dir,6-8 rgb*I, 9 cosOuter,10 cosInner,11 r0^2,12 vol,13 discR,14 leak
# OC: x,y0,z,h,rBase,rTop
@njit(**FM)
def lampvis(px, py, pz, lx, ly, lz, OC):
    v = 1.0
    ax = px-lx; az = pz-lz; l2 = ax*ax+az*az+1e-6
    for k in range(OC.shape[0]):
        s = ((OC[k, 0]-lx)*ax+(OC[k, 2]-lz)*az)/l2
        if s <= 0.03 or s >= 0.995: continue
        ddx = lx+ax*s-OC[k, 0]; ddz = lz+az*s-OC[k, 2]
        y = ly+(py-ly)*s-OC[k, 1]
        if y < -0.05 or y > OC[k, 3]: continue
        rad = OC[k, 4]+(OC[k, 5]-OC[k, 4])*y/OC[k, 3]
        d = math.sqrt(ddx*ddx+ddz*ddz)-rad
        pen = 0.04+0.10*(1-s)*math.sqrt(l2)*0.3
        if d < pen:
            q = ss(-pen, pen, d)
            v *= q
            if v < 0.02: return 0.0
    return v

@njit(**FM)
def lamps_diffuse(x, y, z, nx, ny, nz, L, OC, wrap, shadow):
    r = 0.0; g = 0.0; b = 0.0
    for k in range(L.shape[0]):
        lx = L[k, 0]-x; ly = L[k, 1]-y; lz = L[k, 2]-z
        d2 = lx*lx+ly*ly+lz*lz; d = math.sqrt(d2)+1e-6
        c = -(lx*L[k, 3]+ly*L[k, 4]+lz*L[k, 5])/d
        sp = L[k, 14]+(1-L[k, 14])*ss(L[k, 9], L[k, 10], c)
        if sp <= 0.0005: continue
        a = sp/(d2+L[k, 11])
        nl = ((nx*lx+ny*ly+nz*lz)/d+wrap)/(1+wrap)
        if nl <= 0: continue
        a *= nl
        if a*(L[k, 6]+L[k, 7]+L[k, 8]) < 0.0008: continue
        if shadow: a *= lampvis(x, y, z, L[k, 0], L[k, 1], L[k, 2], OC)
        r += L[k, 6]*a; g += L[k, 7]*a; b += L[k, 8]*a
    return r, g, b

# ------------------------------------------------------------------ footprints
def _print_sprites():
    """0: 설피(타원 테 + 엮은 줄), 1: 장화. 반환 [2, 256(세로=진행방향), 128, 4] = (d/da, d/db, ao, 깊이)"""
    out = np.zeros((2, 256, 128, 4), F)
    a = (np.arange(256)+.5)/256*2-1; b = (np.arange(128)+.5)/128*2-1
    A, B = np.meshgrid(a, b, indexing="ij")
    # 설피: 길이 1.0m, 폭 0.46m (스프라이트는 1.2 x 0.6 m)
    y = A*0.60; x = B*0.30
    w = 0.185*(1+0.16*np.tanh(y*4))
    q = np.clip(y, -0.27, 0.27)
    d = np.hypot(x*(0.2/w), y-q)-0.205
    ring = np.exp(-(d/0.024)**2); ins = 1/(1+np.exp(d/0.010))
    lash = np.zeros_like(x)
    for yy in (-0.17, 0.02, 0.2): lash = np.maximum(lash, np.exp(-((y-yy-0.05*np.abs(x)/0.2)/0.017)**2))
    for xx in (-0.062, 0.062): lash = np.maximum(lash, np.exp(-((x-xx)/0.013)**2))
    dep = 0.030*ins+0.040*ring+0.022*lash*ins-0.012*np.exp(-((d-0.055)/0.03)**2)
    out[0, ..., 3] = cv2.GaussianBlur(dep.astype(F), (0, 0), 1.6)
    # 장화: 스프라이트는 0.36 x 0.18 m
    y = A*0.18; x = B*0.09
    c1 = np.hypot(x, y-np.clip(y, -0.0, 0.085))-0.047; c2 = np.hypot(x, y-np.clip(y, -0.115, -0.06))-0.037
    d = np.minimum(c1, c2); d = np.minimum(d, np.maximum(np.abs(x)-0.031, np.abs(y)-0.09))
    ins = 1/(1+np.exp(d/0.004)); tread = 0.5+0.5*np.sin(y/0.0075)
    dep = ins*(0.030+0.005*tread)-0.006*np.exp(-((d-0.014)/0.008)**2)
    out[1, ..., 3] = cv2.GaussianBlur(dep.astype(F), (0, 0), 1.6)
    for k, (la, lb) in enumerate(((1.2, .6), (.36, .18))):
        D = out[k, ..., 3]
        out[k, ..., 0] = np.gradient(-D, la/256, axis=0); out[k, ..., 1] = np.gradient(-D, lb/128, axis=1)
        bl = cv2.GaussianBlur(D, (0, 0), 6)
        out[k, ..., 2] = np.clip(1-(9 if k == 0 else 12)*np.maximum(D, 0)-6*np.maximum(D-bl, 0), 0.25, 1.05)
        e = np.minimum.reduce([1-np.abs(A), 1-np.abs(B)]); m = np.clip(e/0.08, 0, 1)
        out[k, ..., 0] *= m; out[k, ..., 1] *= m; out[k, ..., 2] = 1+(out[k, ..., 2]-1)*m; out[k, ..., 3] *= m
    return out
PS = _print_sprites()
PSZ = np.array([[0.60, 0.30], [0.18, 0.09]], np.float64)

# PR: x,z,cos,sin(진행방향 (sin,cos)),scale,strength,type
GN = 160
@njit(**FM)
def print_grid(PR, ox, oz, cell):
    G = -np.ones((GN, GN, 8), np.int32)
    for k in range(PR.shape[0]):
        if PR[k, 5] <= 0: continue
        R = (0.66 if PR[k, 6] == 0 else 0.21)*PR[k, 4]
        i0 = int(math.floor((PR[k, 0]-R-ox)/cell)); i1 = int(math.floor((PR[k, 0]+R-ox)/cell))
        j0 = int(math.floor((PR[k, 1]-R-oz)/cell)); j1 = int(math.floor((PR[k, 1]+R-oz)/cell))
        for j in range(max(0, j0), min(GN-1, j1)+1):
            for i in range(max(0, i0), min(GN-1, i1)+1):
                for q in range(8):
                    if G[j, i, q] < 0:
                        G[j, i, q] = k; break
    return G

@njit(**FM)
def print_at(x, z, PR, G, ox, oz, cell, PSt):
    gx = 0.0; gz = 0.0; ao = 1.0; dp = 0.0
    i = int(math.floor((x-ox)/cell)); j = int(math.floor((z-oz)/cell))
    if i < 0 or j < 0 or i >= GN or j >= GN: return gx, gz, ao, dp
    for q in range(8):
        k = G[j, i, q]
        if k < 0: break
        dx = x-PR[k, 0]; dz = z-PR[k, 1]; c = PR[k, 2]; s = PR[k, 3]; sc = PR[k, 4]
        a = (dx*s+dz*c)/sc; b = (dx*c-dz*s)/sc
        ty = int(PR[k, 6]); la = 0.60 if ty == 0 else 0.18; lb = la*0.5
        if abs(a) >= la or abs(b) >= lb: continue
        u = (a/la*0.5+0.5)*256-0.5; v = (b/lb*0.5+0.5)*128-0.5
        iu = int(max(0, min(254, u))); iv = int(max(0, min(126, v))); fu = min(1.0, max(0.0, u-iu)); fv = min(1.0, max(0.0, v-iv))
        st = PR[k, 5]
        w00 = (1-fu)*(1-fv); w10 = fu*(1-fv); w01 = (1-fu)*fv; w11 = fu*fv
        S = PSt[ty]
        da = S[iu, iv, 0]*w00+S[iu+1, iv, 0]*w10+S[iu, iv+1, 0]*w01+S[iu+1, iv+1, 0]*w11
        db = S[iu, iv, 1]*w00+S[iu+1, iv, 1]*w10+S[iu, iv+1, 1]*w01+S[iu+1, iv+1, 1]*w11
        o = S[iu, iv, 2]*w00+S[iu+1, iv, 2]*w10+S[iu, iv+1, 2]*w01+S[iu+1, iv+1, 2]*w11
        d = S[iu, iv, 3]*w00+S[iu+1, iv, 3]*w10+S[iu, iv+1, 3]*w01+S[iu+1, iv+1, 3]*w11
        gx += st*(da*s+db*c); gz += st*(da*c-db*s); ao *= 1+(o-1)*st; dp = max(dp, d*st)
    return gx, gz, ao, dp

# ------------------------------------------------------------------ ground shading
# CK: 얼음 금(도달시각 지도) ckm=[cs,ox,oz], ckt=현재시각
@njit(**FM)
def shade_ground(cam, T, C, E, CLt, GXt, GZt, damp, HX, HZ, SH, MK, H, m, FX, FZ, SF, HF, mf, SS, msS,
                 L, OC, PR, PG, pgm, PSt, CK, ckm, ckt, basis, bright):
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    px = 1/f
    for r in range(Ht):
        for i in range(W):
            t = T[r, i]
            u = (i+0.5-W/2)/f; v = (hy-r-0.5)/f
            if basis[0] > 0:   # 일반 카메라(항공샷)
                dx = basis[1]+basis[4]*u+basis[7]*v; dy = basis[2]+basis[5]*u+basis[8]*v; dz = basis[3]+basis[6]*u+basis[9]*v
            else:
                dx = cam[3]+cam[5]*u; dz = cam[4]+cam[6]*u; dy = v
            if t > 1e8:
                a, b, c = sky(dx, dy, dz, E, CLt, px)
                if E[18] > 0 or E[15] > 0:
                    far = 9000.0
                    k = fogf(E, cam[1], dy*far, far*math.sqrt(dx*dx+dy*dy+dz*dz), cam[0]+dx*6000, cam[2]+dz*6000, CLt) if E[32] > 0 else 1.0
                    a = a*k+E[12]*(1-k); b = b*k+E[13]*(1-k); c = c*k+E[14]*(1-k)
                C[r, i, 0] = a; C[r, i, 1] = b; C[r, i, 2] = c
                continue
            x = cam[0]+dx*t; z = cam[2]+dz*t; y = cam[1]+dy*t
            LL = math.sqrt(dx*dx+dy*dy+dz*dz)
            near = inside(H, m, x, z)
            if near:
                gx = bil(HX, m, x, z); gz = bil(HZ, m, x, z); sh = bil(SH, m, x, z); ice = bil(MK, m, x, z)
            else:
                gx = bil(FX, mf, x, z); gz = bil(FZ, mf, x, z); sh = bil(SF, mf, x, z); ice = 0.0
            mac = math.sqrt(gx*gx+gz*gz)
            foot = t*px/max(0.05, abs(dy)/LL+0.15)
            soft = 1-0.93*ice
            # 눈결 3단계
            sz = 40.0
            w = damp*TN/sz*(1-ss(0.2, 1.2, foot))*soft
            if w > 0: gx += w*tsamp(GXt, x/sz, z/sz); gz += w*tsamp(GZt, x/sz, z/sz)
            sz = 9.3
            w = 0.028*TN/sz*(1-ss(0.03, 0.30, foot))*soft
            if w > 0: gx += w*tsamp(GXt, x/sz+.37, z/sz+.11); gz += w*tsamp(GZt, x/sz+.37, z/sz+.11)
            sz = 1.7
            w = 0.0030*TN/sz*(1-ss(0.004, 0.05, foot))*soft
            if w > 0: gx += w*tsamp(GXt, x/sz+.77, z/sz+.51); gz += w*tsamp(GZt, x/sz+.77, z/sz+.51)
            pao = 1.0; pdp = 0.0
            if PR.shape[0] > 0:
                pgx, pgz, pao, pdp = print_at(x, z, PR, PG, pgm[1], pgm[2], pgm[0], PSt)
                gx += pgx; gz += pgz
            nl = 1/math.sqrt(1+gx*gx+gz*gz); nx = -gx*nl; ny = nl; nz = -gz*nl
            ar = 0.80; ag = 0.85; ab = 0.93
            if E[38] > 0:   # 계절(눈이 걷힌 정도), E[39]=가을
                q = E[38]*ss(-0.25, 0.35, E[38]*1.3-0.6+0.5*tsamp(CLt, x/13, z/13)); w = 0.8+0.4*tsamp(CLt, x/3.1, z/3.1)
                ar += ((0.16+0.24*E[39])*w-ar)*q; ag += ((0.24-0.04*E[39])*w-ag)*q; ab += ((0.09-0.03*E[39])*w-ab)*q
            # 바위
            if mac > 0.55 and ice < 0.1:
                n = fbm(x*0.045+3, z*0.045, 4) if near else fbm(x*0.004, z*0.004, 4)
                k = ss(0.62, 1.05, mac+0.55*n)
                ar += (0.13-ar)*k; ag += (0.14-ag)*k; ab += (0.17-ab)*k
            sdw = sh
            if inside(SS, msS, x, z): sdw *= bil(SS, msS, x, z)
            nm = nx*E[0]+ny*E[1]+nz*E[2]
            nm = (nm+0.12)/1.12
            nm = nm if nm > 0 else 0.0
            amb = E[26]*(0.55+0.45*ny)*pao
            sr = E[33]; sg = E[34]; sb = E[35]
            rr = ar*(sr*amb+E[3]*nm*sdw*(0.4+0.6*pao)); gg = ag*(sg*amb+E[4]*nm*sdw*(0.4+0.6*pao)); bb = ab*(sb*amb+E[5]*nm*sdw*(0.4+0.6*pao))
            lr, lg, lb = lamps_diffuse(x, y, z, nx, ny, nz, L, OC, 0.10, True)
            rr += ar*lr*pao; gg += ag*lg*pao; bb += ab*lb*pao
            # 반짝임
            if E[25] > 0 and ice < 0.5 and t < 26:
                cs = 0.012
                while cs < foot*1.3: cs *= 2
                ia = int(math.floor(x/cs)); ib = int(math.floor(z/cs)); q = h2(ia, ib)
                if q > 0.986:
                    p2 = h2(ia+7, ib+19)
                    k = (0.5+0.5*math.sin(p2*400+cam[0]*9+cam[2]*7+cam[1]*11+x*1.3))**14
                    k *= E[25]*(1-ss(12, 26, t))
                    rr += k*(E[3]*sdw*2.2+lr*1.6); gg += k*(E[4]*sdw*2.2+lg*1.6); bb += k*(E[5]*sdw*2.2+lb*1.6)
            if ice > 0.02:
                # 얼음: 어두운 투명감 + 반사 + 얇게 덮인 눈
                cx = fbm(x*0.16+9, z*0.16, 4)
                dust = ss(-0.10, 0.32, cx+0.25*tsamp(CLt, x/7, z/7)-0.12)
                dust = 1-(1-dust)*(1-0.0)
                fr = (1-abs(dy)/LL)**5
                wx = 0.012*tsamp(GXt, x/6, z/6)*20; wz = 0.012*tsamp(GZt, x/6, z/6)*20
                a, b, c = sky(dx+wx*0.02, abs(dy)+0.02, dz+wz*0.02, E, CLt, -px*6)
                fr = 0.10+0.75*fr
                vein = abs(fbm(x*0.55, z*0.55+4, 3)); vein = 1-ss(0.0, 0.035, vein)
                ir = 0.010+0.02*vein+a*fr; ig = 0.022+0.035*vein+b*fr; ib_ = 0.034+0.045*vein+c*fr
                for k in range(L.shape[0]):  # 등불 반사(세로로 번진)
                    hx = L[k, 0]-x; hz = L[k, 2]-z; hh = L[k, 1]-y
                    dl = math.sqrt(hx*hx+hz*hz+hh*hh)
                    rx = dx/LL; ry = -dy/LL; rz = dz/LL
                    ca = (hx*rx+hh*ry+hz*rz)/dl
                    if ca > 0.8:
                        lat = (hx*dz-hz*dx)/math.sqrt(dx*dx+dz*dz)/dl
                        vv = hh/dl-ry
                        cc = -(hx*L[k, 3]+hh*L[k, 4]+hz*L[k, 5])/dl
                        sp = 0.10+0.90*ss(-0.2, 0.6, cc)
                        q = math.exp(-(lat/0.022)**2-(vv/0.16)**2)*sp*18/(dl*dl+30)
                        ir += L[k, 6]*q*0.10; ig += L[k, 7]*q*0.10; ib_ += L[k, 8]*q*0.10
                k = ice*(1-dust*0.86)
                sx_ = rr; sy_ = gg; sz_ = bb
                rr += (ir-rr)*k; gg += (ig-gg)*k; bb += (ib_-bb)*k
                if pdp > 0: k = min(0.92, pdp*17); rr += (sx_*1.25-rr)*k; gg += (sy_*1.25-gg)*k; bb += (sz_*1.25-bb)*k
                if CK.shape[0] > 2 and inside(CK, ckm, x, z):
                    q = bil(CK, ckm, x, z)
                    if q > 0:
                        pu = (x-ckm[1])/ckm[0]; pv = (z-ckm[2])/ckm[0]
                        tt = CK[int(pv+0.5), int(pu+0.5)]
                        if tt > 0 and tt < ckt:
                            w = min(1.0, (ckt-tt)*5)*0.9
                            fl = 0.35+1.0*math.exp(-(ckt-tt)*2.2)
                            rr += w*(0.55*fl*(sr*3+E[3]*0.8+lr)); gg += w*(0.62*fl*(sg*3+E[4]*0.8+lg)); bb += w*(0.70*fl*(sb*3+E[5]*0.8+lb))
            k = fogf(E, cam[1], dy*t, t*LL, x, z, CLt)
            C[r, i, 0] = rr*k+E[12]*(1-k); C[r, i, 1] = gg*k+E[13]*(1-k); C[r, i, 2] = bb*k+E[14]*(1-k)

@njit(**FM)
def cov_blend(C, COV):
    for i in range(C.shape[1]):
        for r in range(C.shape[0]-1, 0, -1):
            c = COV[r, i]
            if c < 1:
                for k in range(3): C[r, i, k] = C[r, i, k]*c+C[r-1, i, k]*(1-c)

# ------------------------------------------------------------------ SDF actors
# P: 0 type,1 mat,2 k,3-5 c/a,6-8 ba|half,9 ra,10 rb,11 1/|ba|^2|round,12-20 R,21 group,22 op,23-25 bc,26 br,27 aux
NP_ = 28
@njit(**FM)
def prim_d(P, i, x, y, z):
    ty = int(P[i, 0])
    x -= P[i, 3]; y -= P[i, 4]; z -= P[i, 5]
    if ty == 0:
        bx = P[i, 6]; by = P[i, 7]; bz = P[i, 8]
        h = (x*bx+y*by+z*bz)*P[i, 11]
        h = 0.0 if h < 0 else (1.0 if h > 1 else h)
        x -= bx*h; y -= by*h; z -= bz*h
        return math.sqrt(x*x+y*y+z*z)-(P[i, 9]+(P[i, 10]-P[i, 9])*h)
    a = P[i, 12]*x+P[i, 13]*y+P[i, 14]*z
    b = P[i, 15]*x+P[i, 16]*y+P[i, 17]*z
    c = P[i, 18]*x+P[i, 19]*y+P[i, 20]*z
    if ty == 1 or ty == 5:
        rd = P[i, 11]
        if ty == 5:   # 루버(비늘창) 상자
            s = b/0.082; s -= math.floor(s)
            ins = 0.034*(1-s) if abs(b) < P[i, 7]-0.05 else 0.0
            if abs(a) > P[i, 6]-0.045 and abs(c) > P[i, 8]-0.045: ins = 0.0
            qa = abs(a)-P[i, 6]+rd+ins; qc = abs(c)-P[i, 8]+rd+ins
        else:
            qa = abs(a)-P[i, 6]+rd; qc = abs(c)-P[i, 8]+rd
        qb = abs(b)-P[i, 7]+rd
        m = max(qa, max(qb, qc))
        qa = max(qa, 0.0); qb = max(qb, 0.0); qc = max(qc, 0.0)
        return (math.sqrt(qa*qa+qb*qb+qc*qc)+min(m, 0.0)-rd)*(0.8 if ty == 5 else 1.0)
    if ty == 2:       # 원기둥(축=로컬 z)
        rd = P[i, 11]
        qa = math.sqrt(a*a+b*b)-P[i, 9]+rd; qb = abs(c)-P[i, 10]+rd
        m = max(qa, qb); qa = max(qa, 0.0); qb = max(qb, 0.0)
        return math.sqrt(qa*qa+qb*qb)+min(m, 0.0)-rd
    if ty == 3:       # 늘인 토러스(축=로컬 y, 늘임=로컬 z)
        e = P[i, 8]
        c -= max(-e, min(e, c))
        q = math.sqrt(a*a+c*c)-P[i, 9]
        return math.sqrt(q*q+b*b)-P[i, 10]
    if ty == 4:       # 타원체
        ha = P[i, 6]; hb = P[i, 7]; hc = P[i, 8]
        k0 = math.sqrt((a/ha)**2+(b/hb)**2+(c/hc)**2)
        k1 = math.sqrt((a/ha**2)**2+(b/hb**2)**2+(c/hc**2)**2)+1e-9
        return k0*(k0-1)/k1
    if ty == 6:       # 반구 껍질(컵), 열린 쪽 = +z
        r = math.sqrt(a*a+b*b+c*c)
        d = abs(r-P[i, 9])-P[i, 10]
        return max(d, c-0.01)
    if ty == 7:       # 원뿔대(축 = 로컬 y, 아래 반지름 ra, 위 rb, 반높이 half.y)
        h = P[i, 7]; q = math.sqrt(a*a+c*c)
        rr = P[i, 9]+(P[i, 10]-P[i, 9])*(b/h*0.5+0.5)
        return max((q-rr)*0.85, abs(b)-h)
    return 1e9

@njit(**FM)
def sdf(P, act, n, x, y, z):
    d = 1e9; di = -1; dg = 1e9; gi = -1; g = -1.0
    for q in range(n):
        i = act[q]
        if P[i, 21] != g:
            if dg < d: d = dg; di = gi
            dg = 1e9; gi = -1; g = P[i, 21]
        e = prim_d(P, i, x, y, z); k = P[i, 2]; op = P[i, 22]
        if op == 0:
            if e < dg: gi = i
            if k > 0:
                h = k-abs(dg-e)
                if h > 0: dg = min(dg, e)-h*h*0.25/k
                else: dg = min(dg, e)
            else: dg = min(dg, e)
        elif op == 1:
            e = -e
            if k > 0:
                h = k-abs(dg-e)
                if h > 0: dg = max(dg, e)+h*h*0.25/k
                else: dg = max(dg, e)
            else: dg = max(dg, e)
    if dg < d: d = dg; di = gi
    return d, di

@njit(**FM)
def render_sdf(cam, basis, P, MA, MS, ME, T, C, E, CLt, L, OC, A, DS, tile_, stepk, fogon, selfsh):
    """C에 직접 합성, T 갱신. A=알파출력. MA 알베도, MS(spec,gloss,패턴,sheen), ME 발광"""
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]; N = P.shape[0]; px = 1/f
    act = np.empty(N, np.int64)
    for ty in range(0, Ht, tile_):
        for tx in range(0, W, tile_):
            uc = (tx+tile_*0.5-W/2)/f; vc = (hy-ty-tile_*0.5)/f
            if basis[0] > 0:
                Dx = basis[1]+basis[4]*uc+basis[7]*vc; Dy = basis[2]+basis[5]*uc+basis[8]*vc; Dz = basis[3]+basis[6]*uc+basis[9]*vc
            else:
                Dx = cam[3]+cam[5]*uc; Dz = cam[4]+cam[6]*uc; Dy = vc
            DL = math.sqrt(Dx*Dx+Dy*Dy+Dz*Dz); ex = Dx/DL; ey = Dy/DL; ez = Dz/DL
            n = 0; t0 = 1e9; t1 = 0.0
            al = tile_*0.75*px
            for i in range(N):
                vx = P[i, 23]-cam[0]; vy = P[i, 24]-cam[1]; vz = P[i, 25]-cam[2]; R = P[i, 26]
                tp = vx*ex+vy*ey+vz*ez
                if tp+R < 0.05: continue
                q = vx*vx+vy*vy+vz*vz-tp*tp; q = math.sqrt(q) if q > 0 else 0.0
                if q <= R+al*(tp+R)+2*px*tp:
                    act[n] = i; n += 1
                    if P[i, 22] == 0:
                        t0 = min(t0, tp-R); t1 = max(t1, tp+R)
            if n == 0 or t1 <= 0: continue
            t0 = max(0.05, t0*0.97)/DL; t1 = t1*1.03/DL
            for r in range(ty, min(Ht, ty+tile_)):
                for i in range(tx, min(W, tx+tile_)):
                    u = (i+0.5-W/2)/f; v = (hy-r-0.5)/f
                    if basis[0] > 0:
                        dx = basis[1]+basis[4]*u+basis[7]*v; dy = basis[2]+basis[5]*u+basis[8]*v; dz = basis[3]+basis[6]*u+basis[9]*v
                    else:
                        dx = cam[3]+cam[5]*u; dz = cam[4]+cam[6]*u; dy = v
                    LL = math.sqrt(dx*dx+dy*dy+dz*dz)
                    t = t0; best = 1e9; tb = t0; ib = -1; tm = min(t1, T[r, i]+0.03)
                    hit = False
                    for s in range(110):
                        d, di = sdf(P, act, n, cam[0]+dx*t, cam[1]+dy*t, cam[2]+dz*t)
                        q = d/(t*px*LL)
                        if q < best: best = q; tb = t; ib = di
                        if q < 0.35: hit = True; break
                        t += d/LL*stepk
                        if t > tm: break
                    if hit: alp = 1.0
                    else:
                        if best > 1.0 or ib < 0: continue
                        alp = 1-(best-0.35)/0.65
                        if alp <= 0.01: continue
                    t = tb
                    if t > T[r, i]+0.02: continue
                    x = cam[0]+dx*t; y = cam[1]+dy*t; z = cam[2]+dz*t
                    e = max(0.0006, t*px*0.8)
                    a1, _ = sdf(P, act, n, x+e, y-e, z-e); a2, _ = sdf(P, act, n, x-e, y-e, z+e)
                    a3, _ = sdf(P, act, n, x-e, y+e, z-e); a4, _ = sdf(P, act, n, x+e, y+e, z+e)
                    nx = a1-a2-a3+a4; ny = -a1-a2+a3+a4; nz = -a1+a2-a3+a4
                    q = math.sqrt(nx*nx+ny*ny+nz*nz)+1e-9; nx /= q; ny /= q; nz /= q
                    m = int(P[ib, 1]); pat = MS[m, 2]
                    ar = MA[m, 0]; ag = MA[m, 1]; ab = MA[m, 2]; er = ME[m, 0]; eg = ME[m, 1]; eb = ME[m, 2]
                    spec = MS[m, 0]
                    # 로컬 좌표
                    qx = x-P[ib, 3]; qy = y-P[ib, 4]; qz = z-P[ib, 5]
                    if P[ib, 0] == 0:
                        la = (qx*P[ib, 6]+qy*P[ib, 7]+qz*P[ib, 8])*math.sqrt(P[ib, 11]); lb = math.atan2(qx*0.7+qy*0.3, qz)*P[ib, 9]; lc = 0.0
                    else:
                        la = P[ib, 12]*qx+P[ib, 13]*qy+P[ib, 14]*qz; lb = P[ib, 15]*qx+P[ib, 16]*qy+P[ib, 17]*qz; lc = P[ib, 18]*qx+P[ib, 19]*qy+P[ib, 20]*qz
                    fine = 1-ss(0.003, 0.02, t*px)
                    if pat == 1:     # 판자
                        s = lb/0.17; s2 = s-math.floor(s); k = ss(0, 0.07, s2)*ss(0, 0.07, 1-s2)
                        w = 0.62+0.38*k; g_ = 0.8+0.4*h2(int(math.floor(s)), 5)+0.18*fbm(la*0.8+lc*0.8, lb*14, 3)
                        ar *= w*g_; ag *= w*g_; ab *= w*g_
                    elif pat == 2:   # 뜨개
                        s = math.sin(la*210)*math.sin(lb*150+math.sin(la*210)); k = 1+0.28*s*fine
                        ar *= k; ag *= k; ab *= k
                        nx += 0.15*s*fine; ny += 0.12*s*fine
                    elif pat == 3:   # 낡은 칠
                        g_ = fbm(la*5+lc*4+P[ib, 27], lb*5, 4); k = ss(0.10, 0.34, g_)
                        w = 0.93+0.25*g_
                        ar = ar*w*(1-k*0.45); ag = ag*w*(1-k*0.62); ab = ab*w*(1-k*0.75)
                    elif pat == 4:   # 천
                        g_ = fbm(la*16+7, lb*16+lc*16, 3); k = 1+0.22*g_
                        ar *= k; ag *= k; ab *= k; nx += 0.10*g_; ny += 0.06*g_
                    elif pat == 5:   # 렌즈 유리: 동심원
                        q = math.sqrt(la*la+lb*lb); s = 0.80+0.20*math.cos(q*95); w = s*(1.12-0.9*(q/0.40)**2*0.5)
                        er *= w; eg *= w; eb *= w*(0.9+0.1*s)
                    elif pat == 6:   # 창문: 살 + 성에
                        w = 1.0
                        if abs(la) < 0.022 or abs(lb) < 0.022: w = 0.05
                        g_ = tsamp(CLt, la*0.35+.2, lb*0.35); w *= 0.75+0.4*g_
                        q = max(abs(la)/max(P[ib, 6], 0.01), abs(lb)/max(P[ib, 7], 0.01)); w *= 1-0.45*ss(0.72, 1.0, q+0.25*(g_-0.5))
                        er *= w; eg *= w; eb *= w
                    elif pat == 7:   # 모피
                        g_ = fbm(x*95+z*40, y*95-z*31, 3); w = fbm(x*70+9-z*33, y*70+z*52, 3); k = 0.92+0.75*g_*(0.3+0.7*fine)
                        ar *= k; ag *= k; ab *= k; nx += g_*0.9; ny += w*0.9
                    elif pat == 8:   # 나뭇결
                        g_ = fbm(la*3, lb*40+lc*40, 3); k = 1+0.35*g_
                        ar *= k; ag *= k; ab *= k
                    elif pat == 9:   # 루버: 틈으로 새는 빛
                        s = lb/0.082; s -= math.floor(s)
                        g_ = fbm(la*5+lc*4+P[ib, 27], lb*5, 4); w = 0.93+0.25*g_; k = ss(0.14, 0.36, g_)
                        ar = ar*w*(1-k*0.40); ag = ag*w*(1-k*0.55); ab = ab*w*(1-k*0.68)
                        q = (1-ss(0.0, 0.20, s)) if abs(lb) < P[ib, 7]-0.05 else 0.0
                        if abs(la) > P[ib, 6]-0.05 and abs(lc) > P[ib, 8]-0.05: q = 0.0
                        ar *= 1-0.7*q; ag *= 1-0.7*q; ab *= 1-0.7*q
                        er *= q; eg *= q; eb *= q
                    elif pat == 10:  # 볼 홍조가 있는 피부
                        k = P[ib, 27]
                        if k > 0:
                            q = math.exp(-((abs(la)-0.058*k)**2+(lb+0.022*k)**2)/(0.024*k)**2)
                            ar += 0.10*q; ag -= 0.10*q; ab -= 0.07*q
                    elif pat == 11:  # 다이얼
                        s = la*60; s2 = abs(s-math.floor(s)-0.5); w = 0.55+0.45*(1 if s2 > 0.42 else 0)
                        er *= w; eg *= w; eb *= w
                        if abs(la-P[ib, 27]) < 0.004: er = 3.0; eg = 0.35; eb = 0.1
                    if pat == 2 or pat == 4 or pat == 7:
                        q = math.sqrt(nx*nx+ny*ny+nz*nz); nx /= q; ny /= q; nz /= q
                    # AO
                    o1, _ = sdf(P, act, n, x+nx*0.05, y+ny*0.05, z+nz*0.05); o2, _ = sdf(P, act, n, x+nx*0.16, y+ny*0.16, z+nz*0.16)
                    ao = max(0.0, min(1.0, 0.25+0.45*o1/0.05+0.30*o2/0.16)); ao = 0.25+0.75*ao
                    vx = -dx/LL; vy = -dy/LL; vz = -dz/LL
                    nv = max(0.0, nx*vx+ny*vy+nz*vz)
                    # 위에 쌓인 눈(기계/지붕)
                    if MS[m, 3] > 0 and ny > 0.55:
                        g_ = fbm(x*7, z*7, 3); k = ss(0.62, 0.86, ny+0.18*g_)*MS[m, 3]
                        ar += (0.8-ar)*k; ag += (0.85-ag)*k; ab += (0.93-ab)*k; er *= 1-k; eg *= 1-k; eb *= 1-k; spec *= 1-k
                    nm = nx*E[0]+ny*E[1]+nz*E[2]; nm = max(0.0, (nm+0.15)/1.15)
                    if selfsh and nm > 0:
                        q = 0.06; w = 1.0
                        for s in range(14):
                            d, _ = sdf(P, act, n, x+nx*0.01+E[0]*q, y+ny*0.01+E[1]*q, z+nz*0.01+E[2]*q)
                            w = min(w, 0.5+6*d/q)
                            if w <= 0: w = 0.0; break
                            q += max(0.03, d)
                            if q > 2.5: break
                        nm *= w
                    amb = E[26]*(0.45+0.55*(ny*0.5+0.5))*ao
                    rr = ar*(E[33]*amb+E[3]*nm); gg = ag*(E[34]*amb+E[4]*nm); bb = ab*(E[35]*amb+E[5]*nm)
                    lr, lg, lb_ = lamps_diffuse(x, y, z, nx, ny, nz, L, OC, 0.18, False)
                    k = 0.45+0.55*ao
                    rr += ar*lr*k; gg += ag*lg*k; bb += ab*lb_*k
                    fr = (1-nv)**3
                    k = fr*E[36]*ao
                    rr += k*E[33]*(0.3+ar); gg += k*E[34]*(0.3+ag); bb += k*E[35]*(0.3+ab)
                    if spec > 0:
                        gl = MS[m, 1]
                        hx = E[0]+vx; hy_ = E[1]+vy; hz = E[2]+vz; q = math.sqrt(hx*hx+hy_*hy_+hz*hz)
                        s = max(0.0, (nx*hx+ny*hy_+nz*hz)/q)**gl*spec*nm
                        rr += s*E[3]; gg += s*E[4]; bb += s*E[5]
                        # 반사 벡터와 등불
                        q = 2*(nx*vx+ny*vy+nz*vz); ax = q*nx-vx; ay = q*ny-vy; az = q*nz-vz
                        for k_ in range(L.shape[0]):
                            lx = L[k_, 0]-x; ly = L[k_, 1]-y; lz = L[k_, 2]-z; d2 = math.sqrt(lx*lx+ly*ly+lz*lz)
                            c = -(lx*L[k_, 3]+ly*L[k_, 4]+lz*L[k_, 5])/d2
                            sp = L[k_, 14]+(1-L[k_, 14])*ss(L[k_, 9], L[k_, 10], c)
                            if m == 6 and L[k_, 13] > 0:
                                q = ax*L[k_, 3]+ay*L[k_, 4]+az*L[k_, 5]
                                if q < -0.05:
                                    s = (lx*L[k_, 3]+ly*L[k_, 4]+lz*L[k_, 5])/q
                                    wx = ax*s-lx; wy = ay*s-ly; wz = az*s-lz
                                    w = math.sqrt(wx*wx+wy*wy+wz*wz)/L[k_, 13]
                                    s = (1-ss(0.80, 1.0, w))*0.9+0.5*math.exp(-w*w*0.35)*0.35
                                    if w > 1.10 and w < 1.32: s += 0.55
                                    rr += s*1.5; gg += s*0.86; bb += s*0.36
                                continue
                            c = max(0.0, (ax*lx+ay*ly+az*lz)/d2)**gl*spec*sp/(d2*d2+L[k_, 11])
                            rr += c*L[k_, 6]; gg += c*L[k_, 7]; bb += c*L[k_, 8]
                    rr += er; gg += eg; bb += eb
                    if fogon:
                        k = fogf(E, cam[1], dy*t, t*LL, x, z, CLt)
                        rr = rr*k+E[12]*(1-k); gg = gg*k+E[13]*(1-k); bb = bb*k+E[14]*(1-k)
                    C[r, i, 0] += (rr-C[r, i, 0])*alp; C[r, i, 1] += (gg-C[r, i, 1])*alp; C[r, i, 2] += (bb-C[r, i, 2])*alp
                    if alp > 0.5: T[r, i] = t
                    if alp > A[r, i]: A[r, i] = alp
                    DS[r, i, 0] = nx; DS[r, i, 1] = ny; DS[r, i, 2] = nz; DS[r, i, 3] = ar; DS[r, i, 4] = ag; DS[r, i, 5] = ab; DS[r, i, 6] = ao

# ------------------------------------------------------------------ tree sprites
# atlas SP[v, y, x, 8] = r,g,b,a,nx,ny,nz,ao (알파 곱해진 값), 밉은 아래로 이어붙임. lev[k]=(y0,h,w)
@njit(**FM)
def draw_trees(cam, TR, order, SP, LV, T, C, E, CLt, L, OC, time):
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    for qi in range(order.shape[0]):
        k = order[qi]
        vx = TR[k, 0]-cam[0]; vz = TR[k, 2]-cam[2]
        zr = vx*cam[3]+vz*cam[4]; xr = vx*cam[5]+vz*cam[6]
        if zr < 0.5: continue
        s = f/zr; hh = TR[k, 3]; ww = TR[k, 4]
        y1 = hy-(TR[k, 1]-cam[1])*s; y0 = y1-hh*s
        xc = W/2+xr*s; x0 = xc-ww*0.5*s; x1 = xc+ww*0.5*s
        if x1 < 0 or x0 > W or y1 < 0 or y0 > Ht or y1-y0 < 1.5: continue
        v = int(TR[k, 5]); fl = TR[k, 7]
        lv = 0
        while lv < LV.shape[0]-1 and LV[lv, 1] > (y1-y0)*1.4: lv += 1
        oy = LV[lv, 0]; th = LV[lv, 1]; tw = LV[lv, 2]
        LL = math.sqrt(zr*zr+xr*xr)
        fk = fogf(E, cam[1], TR[k, 1]+hh*0.4-cam[1], LL, TR[k, 0], TR[k, 2], CLt)
        near = ss(1.8, 3.6, zr)
        for r in range(max(0, int(y0)), min(Ht, int(y1)+1)):
            vv = (r+0.5-y0)/(y1-y0)
            if vv < 0 or vv >= 1: continue
            hgt = (1-vv)
            sway = 0.012*hgt*hgt*hh*s*math.sin(time*1.3+TR[k, 6]*6.3)*E[37]
            ty_ = vv*th-0.5; iy = int(max(0, ty_)); fy = max(0.0, ty_-iy); iy1 = min(th-1, iy+1)
            wy = TR[k, 1]+hh*hgt
            # 등불(행 단위로 근사)
            lr = 0.0; lg = 0.0; lb = 0.0; ldx = 0.0; ldy = 0.0; ldz = 0.0; lw = 0.0
            for q in range(L.shape[0]):
                lx = L[q, 0]-TR[k, 0]; ly = L[q, 1]-wy; lz = L[q, 2]-TR[k, 2]; d2 = lx*lx+ly*ly+lz*lz; d = math.sqrt(d2)
                c = -(lx*L[q, 3]+ly*L[q, 4]+lz*L[q, 5])/d
                a = (L[q, 14]+(1-L[q, 14])*ss(L[q, 9], L[q, 10], c))/(d2+L[q, 11]+0.8)
                e = a*(L[q, 6]+L[q, 7]+L[q, 8])
                if e < 0.002: continue
                lr += L[q, 6]*a; lg += L[q, 7]*a; lb += L[q, 8]*a
                # 카메라 좌표계 방향
                ldx += e*(lx*cam[5]+lz*cam[6])/d; ldy += e*ly/d; ldz += e*-(lx*cam[3]+lz*cam[4])/d; lw += e
            if lw > 0: ldx /= lw; ldy /= lw; ldz /= lw
            mx = E[0]*cam[5]+E[2]*cam[6]; mz = -(E[0]*cam[3]+E[2]*cam[4])
            for i in range(max(0, int(x0-1)), min(W, int(x1)+2)):
                if zr > T[r, i]: continue
                uu = (i+0.5-sway-x0)/(x1-x0)
                if uu < 0 or uu >= 1: continue
                if fl < 0: uu = 1-uu
                tx = uu*tw-0.5; ix = int(max(0, tx)); fx = max(0.0, tx-ix); ix1 = min(tw-1, ix+1)
                w00 = (1-fx)*(1-fy); w10 = fx*(1-fy); w01 = (1-fx)*fy; w11 = fx*fy
                S = SP[v]
                a = S[oy+iy, ix, 3]*w00+S[oy+iy, ix1, 3]*w10+S[oy+iy1, ix, 3]*w01+S[oy+iy1, ix1, 3]*w11
                if a < 0.01: continue
                q0 = (S[oy+iy, ix, 0]*w00+S[oy+iy, ix1, 0]*w10+S[oy+iy1, ix, 0]*w01+S[oy+iy1, ix1, 0]*w11)/a
                q1 = (S[oy+iy, ix, 1]*w00+S[oy+iy, ix1, 1]*w10+S[oy+iy1, ix, 1]*w01+S[oy+iy1, ix1, 1]*w11)/a
                q2 = (S[oy+iy, ix, 2]*w00+S[oy+iy, ix1, 2]*w10+S[oy+iy1, ix, 2]*w01+S[oy+iy1, ix1, 2]*w11)/a
                nx = (S[oy+iy, ix, 4]*w00+S[oy+iy, ix1, 4]*w10+S[oy+iy1, ix, 4]*w01+S[oy+iy1, ix1, 4]*w11)/a*fl
                ny = (S[oy+iy, ix, 5]*w00+S[oy+iy, ix1, 5]*w10+S[oy+iy1, ix, 5]*w01+S[oy+iy1, ix1, 5]*w11)/a
                nz = (S[oy+iy, ix, 6]*w00+S[oy+iy, ix1, 6]*w10+S[oy+iy1, ix, 6]*w01+S[oy+iy1, ix1, 6]*w11)/a
                ao = (S[oy+iy, ix, 7]*w00+S[oy+iy, ix1, 7]*w10+S[oy+iy1, ix, 7]*w01+S[oy+iy1, ix1, 7]*w11)/a
                if E[38] > 0:
                    q = E[38]; q0 += (0.06+0.10*E[39]-q0)*q; q1 += (0.085-q1)*q; q2 += (0.05-q2)*q
                nm = max(0.0, (nx*mx+ny*E[1]+nz*mz+0.15)/1.15)*ao
                am = E[26]*(0.55+0.45*ny)*ao
                rr = q0*(E[33]*am+E[3]*nm); gg = q1*(E[34]*am+E[4]*nm); bb = q2*(E[35]*am+E[5]*nm)
                if lw > 0:
                    nl = max(0.0, (nx*ldx+ny*ldy+nz*ldz+0.35)/1.35)*(0.4+0.6*ao)
                    rr += q0*lr*nl; gg += q1*lg*nl; bb += q2*lb*nl
                rr = rr*fk+E[12]*(1-fk); gg = gg*fk+E[13]*(1-fk); bb = bb*fk+E[14]*(1-fk)
                a = min(1.0, a)*near
                C[r, i, 0] += (rr-C[r, i, 0])*a; C[r, i, 1] += (gg-C[r, i, 1])*a; C[r, i, 2] += (bb-C[r, i, 2])*a
                if a > 0.6: T[r, i] = zr

@njit(**FM)
def draw_top(cam, basis, TR, SPt, T, C, E, L, OC, y0):
    """항공샷용: 위에서 본 나무"""
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]; n = SPt.shape[0]
    for k in range(TR.shape[0]):
        qx = TR[k, 0]-cam[0]; qy = y0+TR[k, 3]*0.30-cam[1]; qz = TR[k, 2]-cam[2]
        zr = qx*basis[1]+qy*basis[2]+qz*basis[3]
        if zr < 1: continue
        xr = qx*basis[4]+qy*basis[5]+qz*basis[6]; yr = qx*basis[7]+qy*basis[8]+qz*basis[9]
        s = f/zr; sx = W/2+xr*s; sy = hy-yr*s; R = TR[k, 4]*0.56*s
        if sx < -R or sy < -R or sx > W+R or sy > Ht+R: continue
        ca = math.cos(TR[k, 6]*6.28); sa = math.sin(TR[k, 6]*6.28)
        lr, lg, lb = lamps_diffuse(TR[k, 0], y0+TR[k, 3]*0.35, TR[k, 2], 0., 1., 0., L, E0_, 0.8, False)
        for r in range(max(0, int(sy-R)), min(Ht, int(sy+R)+1)):
            for i in range(max(0, int(sx-R)), min(W, int(sx+R)+1)):
                u = (i+0.5-sx)/R; v = (r+0.5-sy)/R
                a_ = u*ca-v*sa; b_ = u*sa+v*ca
                x = (a_*0.5+0.5)*n-0.5; y = (b_*0.5+0.5)*n-0.5
                if x < 0 or y < 0 or x >= n-1 or y >= n-1: continue
                ix = int(x); iy = int(y); fx = x-ix; fy = y-iy
                w00 = (1-fx)*(1-fy); w10 = fx*(1-fy); w01 = (1-fx)*fy; w11 = fx*fy
                a = SPt[iy, ix, 3]*w00+SPt[iy, ix+1, 3]*w10+SPt[iy+1, ix, 3]*w01+SPt[iy+1, ix+1, 3]*w11
                if a < 0.02: continue
                q0 = (SPt[iy, ix, 0]*w00+SPt[iy, ix+1, 0]*w10+SPt[iy+1, ix, 0]*w01+SPt[iy+1, ix+1, 0]*w11)/a
                q1 = (SPt[iy, ix, 1]*w00+SPt[iy, ix+1, 1]*w10+SPt[iy+1, ix, 1]*w01+SPt[iy+1, ix+1, 1]*w11)/a
                q2 = (SPt[iy, ix, 2]*w00+SPt[iy, ix+1, 2]*w10+SPt[iy+1, ix, 2]*w01+SPt[iy+1, ix+1, 2]*w11)/a
                ao = SPt[iy, ix, 7]/a
                nx = (SPt[iy, ix, 4]*ca+SPt[iy, ix, 5]*sa)/a; nz = (-SPt[iy, ix, 4]*sa+SPt[iy, ix, 5]*ca)/a
                wx = nx*basis[4]-nz*basis[7]; wz = nx*basis[6]-nz*basis[9]
                nm = max(0.0, wx*E[0]+wz*E[2]+0.55)*0.8
                C[r, i, 0] += (q0*(E[33]*ao*E[26]+E[3]*nm+lr*ao)-C[r, i, 0])*a; C[r, i, 1] += (q1*(E[34]*ao*E[26]+E[4]*nm+lg*ao)-C[r, i, 1])*a; C[r, i, 2] += (q2*(E[35]*ao*E[26]+E[5]*nm+lb*ao)-C[r, i, 2])*a
                if a > 0.6: T[r, i] = zr
E0_ = np.zeros((0, 6), np.float64)

# ------------------------------------------------------------------ volumetric lamps
@njit(**FM)
def volumetric(cam, basis, T, V, E, CLt, L, OC, div, ns, seed):
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    for r in range(V.shape[0]):
        for i in range(V.shape[1]):
            pr = min(Ht-1, r*div+div//2); pi = min(W-1, i*div+div//2)
            u = (pi+0.5-W/2)/f; v = (hy-pr-0.5)/f
            if basis[0] > 0:
                dx = basis[1]+basis[4]*u+basis[7]*v; dy = basis[2]+basis[5]*u+basis[8]*v; dz = basis[3]+basis[6]*u+basis[9]*v
            else:
                dx = cam[3]+cam[5]*u; dz = cam[4]+cam[6]*u; dy = v
            LL = math.sqrt(dx*dx+dy*dy+dz*dz); dx /= LL; dy /= LL; dz /= LL
            tend = min(T[pr, pi]*LL, 160.0)
            j = h2(i+seed*131, r+seed*57)
            a0 = 0.0; a1 = 0.0; a2 = 0.0
            for k in range(L.shape[0]):
                if L[k, 12] <= 0: continue
                lx = L[k, 0]-cam[0]; ly = L[k, 1]-cam[1]; lz = L[k, 2]-cam[2]
                tp = lx*dx+ly*dy+lz*dz
                hh = lx*lx+ly*ly+lz*lz-tp*tp; hh = math.sqrt(hh+0.02) if hh > 0 else 0.1414
                th0 = math.atan(-tp/hh); th1 = math.atan((tend-tp)/hh)
                ac = 0.0
                for s in range(ns):
                    th = th0+(th1-th0)*(s+j)/ns
                    t = tp+hh*math.tan(th)
                    x = cam[0]+dx*t; y = cam[1]+dy*t; z = cam[2]+dz*t
                    qx = L[k, 0]-x; qy = L[k, 1]-y; qz = L[k, 2]-z; d = math.sqrt(qx*qx+qy*qy+qz*qz)+1e-6
                    c = -(qx*L[k, 3]+qy*L[k, 4]+qz*L[k, 5])/d
                    sp = L[k, 14]*0.5+(1-L[k, 14])*ss(L[k, 9], L[k, 10], c)
                    if sp < 0.002: continue
                    n = 0.35+1.3*tsamp(CLt, x*0.06+E[23]*0.03, z*0.06+y*0.09-E[23]*0.012)
                    ph = 0.6+0.8*max(0.0, -(qx*dx+qy*dy+qz*dz)/d*-1)**4
                    w = sp*n*ph*math.exp(-0.010*t-0.02*d)
                    if d > 0.5: w *= lampvis(x, y, z, L[k, 0], L[k, 1], L[k, 2], OC)
                    ac += w
                ac *= (th1-th0)/hh/ns*L[k, 12]
                a0 += ac*L[k, 6]; a1 += ac*L[k, 7]; a2 += ac*L[k, 8]
            V[r, i, 0] = a0; V[r, i, 1] = a1; V[r, i, 2] = a2

# ------------------------------------------------------------------ snowfall
@njit(**FM)
def snowfall(cam, basis, T, C, E, L, N, time, vx, vy, vz, bx, by, bz, size, amt, blur, shut):
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    for k in range(N):
        r1 = h2(k, 11); r2 = h2(k, 23); r3 = h2(k, 37); r4 = h2(k, 53)
        sp = 0.7+0.6*r4
        wob = 0.25*math.sin(time*(0.8+r1)+r2*50)
        px = r1*bx+vx*time*sp+wob; py = r2*by+vy*time*sp; pz = r3*bz+vz*time*sp+0.2*math.cos(time*(0.7+r3)+r1*40)
        # 카메라 주변 상자로 래핑
        ox = cam[0]-bx/2; oy = cam[1]-by*0.45; oz = cam[2]-bz/2
        px = ox+(px-ox)%bx; py = oy+(py-oy)%by; pz = oz+(pz-oz)%bz
        qx = px-cam[0]; qy = py-cam[1]; qz = pz-cam[2]
        if basis[0] > 0:
            zr = qx*basis[1]+qy*basis[2]+qz*basis[3]; xr = qx*basis[4]+qy*basis[5]+qz*basis[6]; yr = qx*basis[7]+qy*basis[8]+qz*basis[9]
            svx = vx*basis[4]+vy*basis[5]+vz*basis[6]; svy = vx*basis[7]+vy*basis[8]+vz*basis[9]
        else:
            zr = qx*cam[3]+qz*cam[4]; xr = qx*cam[5]+qz*cam[6]; yr = qy
            svx = vx*cam[5]+vz*cam[6]; svy = vy
        if zr < 0.35: continue
        s = f/zr; sx = W/2+xr*s; sy = hy-yr*s
        if sx < -30 or sy < -30 or sx > W+30 or sy > Ht+30: continue
        rad = size*(0.6+0.8*r4)*s; coc = blur*abs(1/zr-1/9.0)*f*0.02
        R = math.sqrt(rad*rad+coc*coc+0.35)
        if R > 26: continue
        al = amt*min(1.0, rad*rad/(R*R)*2.2)
        edge = ss(0.35, 1.0, zr)*(1-ss(bz*0.36, bz*0.5, zr)); al *= edge
        if al < 0.004: continue
        nx_ = int(sx); ny_ = int(sy)
        if nx_ >= 0 and ny_ >= 0 and nx_ < W and ny_ < Ht and T[ny_, nx_] < zr: continue
        cr = E[33]*1.5+E[3]*0.55; cg = E[34]*1.5+E[4]*0.55; cb = E[35]*1.5+E[5]*0.55
        for q in range(L.shape[0]):
            lx = L[q, 0]-px; ly = L[q, 1]-py; lz = L[q, 2]-pz; d2 = lx*lx+ly*ly+lz*lz; d = math.sqrt(d2)
            c = -(lx*L[q, 3]+ly*L[q, 4]+lz*L[q, 5])/d
            a = (L[q, 14]+(1-L[q, 14])*ss(L[q, 9], L[q, 10], c))/(d2+0.5)*0.9
            cr += L[q, 6]*a; cg += L[q, 7]*a; cb += L[q, 8]*a
        # 셔터 스트릭
        mx = svx*shut*s; my = -svy*shut*s; ml = math.sqrt(mx*mx+my*my)
        ns = 1 if ml < R*0.7 else min(9, int(ml/(R*0.6))+1)
        al2 = al/ns**0.72
        for q in range(ns):
            w = (q+0.5)/ns-0.5; ax = sx+mx*w; ay = sy+my*w
            for r in range(max(0, int(ay-R-1)), min(Ht, int(ay+R+2))):
                for i in range(max(0, int(ax-R-1)), min(W, int(ax+R+2))):
                    d2 = ((i+0.5-ax)**2+(r+0.5-ay)**2)/(R*R)
                    if d2 < 1.3:
                        a = al2*(1-ss(0.35, 1.3, d2))
                        C[r, i, 0] += (cr-C[r, i, 0])*a; C[r, i, 1] += (cg-C[r, i, 1])*a; C[r, i, 2] += (cb-C[r, i, 2])*a

@njit(**FM)
def drift(cam, T, C, E, L, CLt, amt, time, vel, top, div):
    """땅 가까이 흐르는 눈보라/안개. top=높이 스케일"""
    W = int(cam[9]); Ht = int(cam[10]); f = cam[7]; hy = cam[8]
    for r in range(Ht):
        for i in range(W):
            t = min(T[r, i], 90.0)
            u = (i+0.5-W/2)/f; v = (hy-r-0.5)/f
            dx = cam[3]+cam[5]*u; dz = cam[4]+cam[6]*u
            a = 0.0
            for s in range(4):
                q = t*(0.22+0.26*s)
                if q > t: q = t
                y = cam[1]+v*q
                g = math.exp(-max(0.0, y)/top)
                x = cam[0]+dx*q; z = cam[2]+dz*q
                n = tsamp(CLt, x*0.021-time*vel*0.021+.13*s, z*0.021+y*0.10+.37*s)*tsamp(CLt, x*0.083-time*vel*0.09, y*0.20+z*0.05+.21*s)
                a += g*n*min(1.0, q/9)
            a = 1-math.exp(-a*amt)
            cr = E[12]*1.25+E[33]*0.35; cg = E[13]*1.25+E[34]*0.35; cb = E[14]*1.25+E[35]*0.35
            C[r, i, 0] += (cr-C[r, i, 0])*a; C[r, i, 1] += (cg-C[r, i, 1])*a; C[r, i, 2] += (cb-C[r, i, 2])*a

# ------------------------------------------------------------------ post
@njit(**FM)
def tonemap(C, B, expo, sat, vig, lift, tint, G, gi, gj, gamt, fade, O):
    Ht = C.shape[0]; W = C.shape[1]; n = G.shape[0]
    for r in range(Ht):
        for i in range(W):
            x = (i+0.5)/W-0.5; y = ((r+0.5)/Ht-0.5)
            v = 1-vig*(x*x*2.6+y*y*1.5)
            a = (C[r, i, 0]+B[r, i, 0])*expo*v*tint[0]; b = (C[r, i, 1]+B[r, i, 1])*expo*v*tint[1]; c = (C[r, i, 2]+B[r, i, 2])*expo*v*tint[2]
            # 하이라이트 채도 누출
            m = max(a, max(b, c))
            if m > 1:
                k = min(0.55, (m-1)*0.055); a += (m-a)*k; b += (m-b)*k*0.92; c += (m-c)*k*0.75
            a = a*(2.51*a+0.03)/(a*(2.43*a+0.59)+0.14); b = b*(2.51*b+0.03)/(b*(2.43*b+0.59)+0.14); c = c*(2.51*c+0.03)/(c*(2.43*c+0.59)+0.14)
            l = 0.3*a+0.59*b+0.11*c
            a = l+(a-l)*sat; b = l+(b-l)*sat; c = l+(c-l)*sat
            g = (G[(r+gi) % n, (i+gj) % n])*gamt*(0.35+1.3*math.sqrt(max(0.0, l))*(1-0.6*l))
            for k, q in ((0, a), (1, b), (2, c)):
                q = 0.0 if q < 0 else (1.0 if q > 1 else q)
                q = q**0.4545
                q = (lift+(1-lift)*q+g)*fade*255
                O[r, i, k] = 0 if q < 0 else (255 if q > 255 else int(q+0.5))

GRAIN = cv2.GaussianBlur(np.random.default_rng(3).standard_normal((1024, 1024)).astype(F), (0, 0), 0.7)
GRAIN /= GRAIN.std()

def bloom(C, thr, amt, warm=1.0):
    h, w = C.shape[:2]
    s = cv2.resize(C, (w//4, h//4), interpolation=cv2.INTER_AREA)
    b = np.maximum(s-thr, 0); b = np.minimum(b, 14)
    out = np.zeros_like(b)
    for sg, k in ((2.2, .42), (6, .30), (17, .20), (48, .14)):
        if sg > 10:
            q = cv2.resize(b, (w//32, h//32), interpolation=cv2.INTER_AREA); q = cv2.GaussianBlur(q, (0, 0), sg/8)
            out += k*cv2.resize(q, (w//4, h//4), interpolation=cv2.INTER_CUBIC)
        else: out += k*cv2.GaussianBlur(b, (0, 0), sg)
    out += 0.10*s_soft(s)
    return np.maximum(cv2.resize(out*amt, (w, h), interpolation=cv2.INTER_LINEAR), 0)

def s_soft(s):
    return cv2.GaussianBlur(np.minimum(s, 2), (0, 0), 9)-np.minimum(s, 2)*0.0

def dof(C, T, focus, k, maxr=9.0):
    """단순 피사계 심도: 흐림 단계 3장을 깊이로 섞는다."""
    coc = np.abs(1/np.minimum(T, 1e4)-1/focus)*k
    coc = np.minimum(coc, maxr).astype(F)
    near = (T < focus)
    c2 = cv2.GaussianBlur(np.where(near, coc, 0).astype(F), (0, 0), 6)
    coc = np.maximum(coc, np.minimum(c2*1.4, maxr))
    lv = [C]; sg = [0, 2.0, 4.5, maxr]
    for s in sg[1:]:
        if s > 3:
            q = cv2.resize(C, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
            q = cv2.GaussianBlur(q, (0, 0), s/2); q = cv2.resize(q, (C.shape[1], C.shape[0]), interpolation=cv2.INTER_LINEAR)
        else: q = cv2.GaussianBlur(C, (0, 0), s)
        lv.append(q)
    out = C.copy()
    for a in range(3):
        w = np.clip((coc-sg[a])/(sg[a+1]-sg[a]), 0, 1)[..., None]
        out = out*(1-w)+lv[a+1]*w
    return out.astype(F)

# ------------------------------------------------------------------ env
def env(sun=(0.4, 0.5, 0.6), suncol=(0.30, 0.40, 0.62), zen=(0.006, 0.013, 0.036), hor=(0.035, 0.065, 0.13), fog=(0.03, 0.055, 0.11), fogd=0.004,
        hfog=(0, 60, 0), stars=0.9, cloud=0.35, moonr=0.028, moonI=5.0, glow=1.0, cloudcol=(0.03, 0.05, 0.09), sparkle=1.0, amb=1.0,
        ambcol=(0.055, 0.095, 0.19), rim=1.6, wind=1.0, time=0.0, gradk=3.6, skyfog=0):
    E = np.zeros(40, np.float64); s = np.array(sun, float); s /= np.linalg.norm(s)
    E[0:3] = s; E[3:6] = suncol; E[6:9] = zen; E[9:12] = hor; E[12:15] = fog; E[15] = fogd; E[16], E[17], E[18] = hfog
    E[19] = stars; E[20] = cloud; E[21] = moonr; E[22] = moonI; E[23] = time; E[25] = sparkle; E[26] = amb; E[27] = glow
    E[28:31] = cloudcol; E[31] = gradk; E[32] = skyfog; E[33:36] = ambcol; E[36] = rim; E[37] = wind
    return E

def lamp(pos, d, col, I, outer=50, inner=20, r0=0.3, vol=0.05, disc=0.0, leak=0.0):
    d = np.array(d, float); d /= np.linalg.norm(d)
    return [*pos, *d, col[0]*I, col[1]*I, col[2]*I, math.cos(math.radians(outer)), math.cos(math.radians(inner)), r0*r0, vol, disc, leak]

NOBASIS = np.zeros(10, np.float64)
def look(pos, target, f, W, Ht, up=(0, 1, 0)):
    """일반 카메라(기울기 큰 샷). cam, basis 반환"""
    p = np.array(pos, float); fw = np.array(target, float)-p; fw /= np.linalg.norm(fw)
    r = np.cross(np.array(up, float), fw); r /= np.linalg.norm(r); u = np.cross(fw, r)
    c = np.array([*p, fw[0], fw[2], r[0], r[2], f, Ht/2, W, Ht], np.float64)
    return c, np.array([1, *fw, *r, *u], np.float64)

E0 = np.zeros((0, 6), np.float64); L0 = np.zeros((0, 15), np.float64); PR0 = np.zeros((0, 7), np.float64)
CK0 = np.zeros((1, 1), F); CKM = np.array([1., 0, 0])
MISS = np.zeros((4, 4), F); MISSM = np.array([1., 1e9, 1e9])

def render(cam, E, loc, P=None, mats=None, lamps=None, occ=None, trees=None, prints=None, basis=NOBASIS, crack=None, ckt=0.0,
           snow=None, blow=None, damp=0.10, plane=None, voln=8, voldiv=3, frame=0, tmax=16000, step=0.010, selfsh=True, stepk=0.92,
           dofp=None, thr=0.9, bloomk=1.0, expo=1.0, sat=1.06, vig=0.55, lift=0.012, tint=(1, 1, 1), grain=0.013, fade=1.0, raw=False,
           fogactors=True, tilepx=16):
    W, Ht = int(cam[9]), int(cam[10])
    T = np.full((Ht, W), 1e9, np.float64); COV = np.ones((Ht, W), F); C = np.zeros((Ht, W, 3), F)
    L = np.array(lamps, np.float64) if lamps else L0
    OC = np.array(occ, np.float64) if occ is not None and len(occ) else E0
    PR = prints if prints is not None and len(prints) else PR0
    n, fr = loc["near"], loc["far"]
    if basis[0] > 0:
        for r in range(Ht):
            v = (cam[8]-r-0.5)/cam[7]; u = (np.arange(W)+0.5-W/2)/cam[7]
            dy = basis[2]+basis[5]*u+basis[8]*v
            T[r] = np.where(dy < -1e-4, -(cam[1]-(plane or 0.0))/np.minimum(dy, -1e-4), 1e9)
    elif plane is not None: plane_depth(cam, T, float(plane))
    else: march(cam, n["H"], n["m"], fr["H"], fr["m"], TD, damp, T, COV, float(tmax), step)
    cell = 1.6; ox = oz = 0.0
    if len(PR):
        cx, cz = PR[:, 0].mean(), PR[:, 1].mean(); ext = max(np.ptp(PR[:, 0]), np.ptp(PR[:, 1]))+3; cell = max(1.0, ext/(GN-2))
        ox, oz = cx-cell*GN/2, cz-cell*GN/2
        ox = (PR[:, 0].min()+PR[:, 0].max())/2-cell*GN/2; oz = (PR[:, 1].min()+PR[:, 1].max())/2-cell*GN/2
    PG = print_grid(PR, ox, oz, cell); pgm = np.array([cell, ox, oz])
    S = loc.get("tshadow", (MISS, MISSM)); K = crack if crack is not None else (CK0, CKM)
    shade_ground(cam, T, C, E, CL, TGX, TGZ, damp, n["GX"], n["GZ"], n["SH"], n["MK"], n["H"], n["m"], fr["GX"], fr["GZ"], fr["SH"], fr["H"], fr["m"],
                 S[0], S[1], L, OC, PR, PG, pgm, PS, K[0], K[1], ckt, basis, 1.0)
    if basis[0] == 0 and plane is None: cov_blend(C, COV)
    A = np.zeros((Ht, W), F); DS = np.zeros((Ht, W, 7), F) if raw else _ds(Ht, W)
    if P is not None and len(P):
        MA, MS, ME = mats
        render_sdf(cam, basis, P, MA, MS, ME, T, C, E, CL, L, OC, A, DS, tilepx, stepk, fogactors, selfsh)
    if trees is not None and len(trees) and basis[0] == 0:
        zr = (trees[:, 0]-cam[0])*cam[3]+(trees[:, 2]-cam[2])*cam[4]
        o = np.argsort(-zr); o = o[zr[o] > 0.5].astype(np.int64)
        draw_trees(cam, trees, o, loc["sprites"][0], loc["sprites"][1], T, C, E, CL, L, OC, float(E[23]))
    if trees is not None and len(trees) and basis[0] > 0: draw_top(cam, basis, trees, loc["top"], T, C, E, L, OC, float(plane or 0.))
    if raw: return C, T, A, DS
    if dofp: C = dof(C, T.astype(F), *dofp)
    if blow: drift(cam, T, C, E, L, CL, blow[0], float(E[23]), blow[1], blow[2], 1)
    if len(L) and voln:
        V = np.zeros((Ht//voldiv+1, W//voldiv+1, 3), F)
        volumetric(cam, basis, T, V, E, CL, L, OC, voldiv, voln, frame)
        V = cv2.GaussianBlur(V, (0, 0), 1.3); V = cv2.resize(V, (V.shape[1]*voldiv, V.shape[0]*voldiv), interpolation=cv2.INTER_LINEAR)[:Ht, :W]
        C += V
    if snow:
        snowfall(cam, basis, T, C, E, L, int(snow["n"]), float(snow["t"]), *map(float, snow["v"]), *map(float, snow.get("box", (26, 14, 26))),
                 snow.get("size", 0.008), snow.get("amt", 0.85), snow.get("blur", 1.0), snow.get("shut", 0.018))
    B = bloom(C, thr, bloomk)
    O = np.empty((Ht, W, 3), np.uint8)
    tonemap(C, B, expo, sat, vig, lift, np.array(tint, np.float64), GRAIN, (frame*389) % 1024, (frame*631) % 1024, grain, fade, O)
    return O

_DS = {}
def _ds(h, w):
    if (h, w) not in _DS: _DS[(h, w)] = np.zeros((h, w, 7), F)
    return _DS[(h, w)]
