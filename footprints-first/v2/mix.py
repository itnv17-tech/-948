"""음악 + 효과음 + 내레이션 -> 최종 음향. 목소리가 나올 때만 음악을 낮추고, 전체 음량은 직선으로만 맞춤(장면 사이의 조용함과 큼을 지킴)"""
from snd import *; from cut import *; import sys
L = lambda n: np.load(f"{SP}/a2/{n}.npy"); m, f, v, on = L("mus"), L("fol"), L("voc"), L("von"); N = min(map(len, (m, f, v, on))); m, f, v, on = m[:N], f[:N], v[:N], on[:N]
e = maximum_filter1d(on, n_(.30)); e = uniform_filter1d(uniform_filter1d(e.astype(np.float64), n_(.22)), n_(.22)); e = np.maximum(e, np.roll(uniform_filter1d(e, n_(.5)), n_(.22))*.9)
DB = dict(S01=3, S06=2, S09=2, S12b=2, S14=4, S14b=3, S14c=3, S16=5, S18=5, S19=6, S20=-1, S21=2, S22=2, S22b=6, S23=4, S24=4, S25a=3, S25=4, S25b=8, S25c=6, S26=2, S27=4, S28=0, S31=2, S32=1, S33=1, S34=1)         # 장면별 음악 크기(dB)
_p = [q for s, d, _ in CUT for q in ((at(s)+.12, DB.get(s, 0)), (at(s)+d-.12, DB.get(s, 0)))]; m = m*(10**(np.interp(np.arange(N)/SR, *zip(*_p))/20))[:, None]
m = m*(10**(-5.*e/20))[:, None]; f = f*(10**(-3.*e/20))[:, None]; bed = m+f; x = bed+v*1.42
G = float(sys.argv[1]) if len(sys.argv) > 1 else 0.; g = 10**((-15.2+G-lufs(x[np.abs(x).max(1) > 1e-6] if False else x))/20); y = limit(x*g, 10**(-1.3/20)); y = fade(y, .02, 1.2); sf.write(f"{SP}/a2/mix.wav", y.astype(np.float32), SR, subtype="PCM_24"); np.save(f"{SP}/a2/bed.npy", (bed*g).astype(np.float32))
if __name__ == "__main__":
    print("gain", round(20*np.log10(g), 1), "LUFS", round(float(lufs(y)), 1), "peak", round(20*np.log10(np.abs(y).max()), 2), "limited", round(float((np.abs(x*g).max(1) > 10**(-1.3/20)).mean()*100), 3), "%")
    hp = lambda q: filt(q, 200, None, 4); B, V_, Y = hp(bed*g), hp(v*1.42*g), hp(y); M_ = hp(m*g); F_ = hp(f*g)
    for k, (s, d, _) in enumerate(CUT): i, j = n_(at(s)), n_(at(s)+d); print(f"{s:5s} mus {lufs(M_[i:j]):6.1f} sfx {lufs(F_[i:j]):6.1f} v {max(-99, lufs(V_[i:j])):6.1f} all {lufs(Y[i:j]):6.1f}", end="\n" if k % 3 == 2 else " | ")
    print(); import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; K = kw(y)**2; w = n_(1.); st_ = -.691+10*np.log10(uniform_filter1d(K.sum(1), w)[::n_(.1)]+1e-9); K2 = kw((m*g))**2; sm_ = -.691+10*np.log10(uniform_filter1d(K2.sum(1), w)[::n_(.1)]+1e-9); fig = plt.figure(figsize=(19, 4)); t = np.arange(len(st_))*.1; plt.plot(t, st_, lw=.8); plt.plot(t, sm_, lw=.8, c="r"); plt.ylim(-60, -5); [(plt.axvline(at(s), c="#ccc", lw=.5), plt.text(at(s), -8+(i % 2)*2, s, fontsize=6)) for i, (s, _, _) in enumerate(CUT)]; plt.xlim(0, DUR); plt.tight_layout(); plt.savefig(f"{SP}/a2/arc.png", dpi=100)
