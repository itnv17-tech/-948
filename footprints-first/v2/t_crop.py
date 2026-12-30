import sys; sys.path.insert(0, ".")
from shots import *; import post
n, t, x0, x1, y0, y1 = sys.argv[1], *map(float, sys.argv[2:7]); w = int(sys.argv[7]) if len(sys.argv) > 7 else 1600; reset(); q = ALL[n](); (q.get("upd") or (lambda t: 0))(t); setcam(q["cam"](t)); f = f"{SP}/rt/crop_{n}"; render(f, w, int(os.environ.get("SPP", "24")), crop=(x0, x1, y0, y1)); import cv2; im = look.read(f+".exr"); cv2.imwrite(f+".png", look.grade(im, **{**post.LOOK.get(n, post.LOOK["*"]), "vig": 0})[..., ::-1]); print(im.shape)
