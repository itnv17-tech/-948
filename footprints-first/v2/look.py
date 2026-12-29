"""렌더(선형) -> 필름 룩. 블룸, 톤매핑, 색보정, 비네트, 그레인"""
import os; os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
import cv2, numpy as np
def read(p, z=False):
    import OpenEXR
    with OpenEXR.File(p) as f: c = f.channels(); a = {k: np.array(x.pixels, np.float32) for k, x in c.items()}
    k = [x for x in a if a[x].ndim == 3 and a[x].shape[2] >= 3 and "epth" not in x and ".Z" not in x]; im = a[k[0]][..., :3] if k else np.stack([a[next(x for x in a if x.endswith(q))] for q in "RGB"], -1)
    if not z: return im
    d = [x for x in a if x.endswith(".Z") or x.endswith("Depth.Z") or x == "Z" or "epth" in x]; dz = a[d[0]]; return im, (dz if dz.ndim == 2 else dz[..., 0])
def bloom(x, k=.06, thr=1., sizes=(4, 12, 40, 110)):
    h, w = x.shape[:2]; s = w/1920; b = np.maximum(x-thr, 0); b = np.minimum(b, 30); o = np.zeros_like(x)
    for q in sizes:
        d = max(1, int(q*s/3)); y = cv2.resize(b, (max(4, w//d), max(4, h//d)), interpolation=cv2.INTER_AREA); y = cv2.GaussianBlur(y, (0, 0), max(.6, q*s/d)); o += cv2.resize(y, (w, h), interpolation=cv2.INTER_LINEAR)
    return x+o*k
def tone(x):            # 필름 곡선(ACES 근사, 어두운 쪽을 눌러 줌)
    a, b, c, d, e = 2.51, .03, 2.43, .59, .14; return np.clip(x*(a*x+b)/(x*(c*x+d)+e), 0, 1)
def grade(x, expo=1., sat=1., shadow=(.96, 1., 1.06), high=(1.03, 1., .95), bk=.06, thr=1., vig=.35, grain=.02, seed=0, lift=0.):
    x = np.nan_to_num(x, posinf=50, neginf=0)*expo; x = bloom(np.maximum(x, 0), bk, thr); h, w = x.shape[:2]
    if vig: Y, X = np.mgrid[0:h, 0:w]; r = ((X/w-.5)*2)**2*.8+((Y/h-.5)*2)**2*.35; x *= (1-vig*np.clip(r, 0, 1.4)**1.2)[..., None].astype(np.float32)
    y = tone(x*.8); l = (y@np.array([.2126, .7152, .0722], np.float32))[..., None]; y = l+(y-l)*sat; y = y*(np.array(shadow, np.float32)*(1-l)+np.array(high, np.float32)*l); y = np.clip(y, 0, 1)**(1/2.2)
    if grain:
        g = np.random.default_rng(seed).standard_normal((h, w, 3)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .55*w/1600+.2); g = g*.35+g.mean(2, keepdims=True)*1.1; g /= g.std(); y = y+g*grain*(.35+.9*np.sqrt(np.clip(l, 0, 1))*(1-l*.6))
    return (np.clip(y+lift, 0, 1)*255+.5).astype(np.uint8)
def show(p, out, **k): cv2.imwrite(out, grade(read(p), **k)[..., ::-1])
