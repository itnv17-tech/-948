import sys; sys.path.insert(0, ".")
from act import *
S = reset(); A = Actor("hood"); 
def low(): return {k: round(float(A.B.skin(v, W)[:, 2].min()+A.root.location[2]), 3) for k, (v, W, o) in A.P.parts.items() if k in ("shoes", "suit", "body")}
print("fz", A.fz); A.place(0, 0).base().done(); print("stand", low())
for p in np.arange(0, 1, .125): A.walk(p).done(); print("walk", p, low())
A.sit().done(); print("sit", low()); print("hip", A.B.at("upperleg01.L")+V(0, 0, A.fz), "ankle", A.B.at("foot.L")+V(0, 0, A.fz), "rest ankle", A.B.head[A.B.ix["foot.L"]]+V(0, 0, A.fz))
