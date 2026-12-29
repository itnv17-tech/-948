import sys; sys.path.insert(0, ".")
from world import *
for pr in (range(1, 41), range(1, 5)):
    F = Field(pr); ys = np.arange(.6, 1.4, .08); X, Y = np.meshgrid([.17], ys); print(np.round(F.h(X, Y)[:, 0], 3))
    for r, a in ((.0065, (-1.1, 1.1, .20, 3.2)), (.0035, (-.55, .75, .35, 1.75))): xs = np.arange(a[0], a[1], r); ys_ = np.arange(a[2], a[3], r); X, Y = np.meshgrid(xs, ys_); Z = F.h(X, Y); d = F.Z0-Z; print(r, "pair", d[(np.abs(X-.17) < .03) & (np.abs(Y-1.05) < .1)].mean().round(3), "p1", d[(np.abs(X-.17) < .03) & (np.abs(Y-2.3) < .1)].mean().round(3) if a[3] > 2.4 else "")
