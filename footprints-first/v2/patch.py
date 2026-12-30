"""이미 그린 키프레임의 일부만 다시 그려 붙임 (장면을 조금 고쳤을 때 전체를 다시 그리지 않으려고)
python patch.py S36c x0,y0,x1,y1 [처음 간격]   좌표는 1920x804 화면 기준. 여러 프로세스로 나눌 때는 처음=번호, 간격=개수. FE=경계를 섞는 폭(화소), KEYS=0-67: 이 범위의 키만"""
from shots import *
import OpenEXR, shutil, glob
if __name__ == "__main__":
    n = sys.argv[1]; x0, y0, x1, y1 = [float(a) for a in sys.argv[2].split(",")]; a, b = (int(v) for v in sys.argv[3:5]) if len(sys.argv) > 4 else (0, 1); reset(); q = ALL[n](); N, ks, mode = plan(q); d = meta(n, q); w, spp = quality(n, q, len(ks), mode); s = w/1920; FE = float(os.environ.get("FE", 9))*s; T = time.time(); X0, Y0, X1, Y1 = (v if 0 < v < m_ else (-99 if v <= 0 else m_+99) for v, m_ in ((x0, 1920), (y0, 804), (x1, 1920), (y1, 804)))      # 화면 끝에 닿는 변은 흐리게 섞지 않음
    lo, hi = (int(v) for v in os.environ.get("KEYS", f"0-{N}").split("-")); ks = [i for i in ks if lo <= i <= hi]; still = lambda i, j: all(np.allclose(np.ravel(v).astype(float), np.ravel(q["cam"](j/24)[k]).astype(float), atol=1e-5) for k, v in q["cam"](i/24).items() if v is not None)
    for c, i in enumerate(ks[a::b]):
        f = f"{d}/{i:04d}.exr"; t = f"{d}/{i:04d}_p"; whole = False
        if not os.path.exists(f):                                                          # 새로 넣은 키: 카메라가 그대로면 가까운 키의 배경을 쓰고, 움직이면 전체를 그림
            old = [int(os.path.basename(g)[:4]) for g in glob.glob(d+"/[0-9][0-9][0-9][0-9].exr")]; j = min(old, key=lambda k: abs(k-i)); whole = not still(i, j)
            if not whole: shutil.copy(f"{d}/{j:04d}.exr", f+f"_{a}"); os.replace(f+f"_{a}", f)
        (q.get("upd") or (lambda t: 0))(i/24); setcam(q["cam"](i/24)); C = scene().cycles; C.adaptive_min_samples = min(8, spp); C.adaptive_threshold = .05; C.denoising_prefilter = "FAST"; C.denoising_quality = "BALANCED"; render(t, w, spp, passes=("z",), **({} if whole else dict(crop=(x0/1920, x1/1920, 1-y1/804, 1-y0/804), full=True)))
        if whole: os.replace(t+".exr", f); print(n, i, round((time.time()-T)/(c+1), 1), "s (whole)", flush=True); continue
        with OpenEXR.File(f) as A, OpenEXR.File(t+".exr") as B:
            for p, g in zip(A.parts, B.parts):
                for k in p.channels:
                    P, G = p.channels[k].pixels, g.channels[k].pixels; h, W = P.shape[:2]; Y, X = np.mgrid[0:h, 0:W]; e = np.minimum(np.minimum(X-X0*s, X1*s-1-X), np.minimum(Y-Y0*s, Y1*s-1-Y)); m = np.clip((e-2)/FE, 0, 1) if "Depth" not in k and k != "Z" else (e > 2+FE/2).astype(float); m = m*m*(3-2*m); m = m[..., None] if P.ndim == 3 else m
                    on = m > 0; P[...] = np.where(on, P*(1-m)+np.where(on, G, 0)*m, P).astype(P.dtype)
            A.write(t+"n.exr")
        os.remove(t+".exr"); os.replace(t+"n.exr", f); print(n, i, round((time.time()-T)/(c+1), 1), "s", flush=True)
