"""편집표: 샷 순서와 길이, 내레이션과 소리의 기준 시각"""
FPS = 24
CUT = [  # (샷, 길이, {내레이션: 샷 안에서 시작하는 시각})
 ("S01", 10.4, dict(a1=6.5)), ("S02", 6.2, dict(a2=.7)), ("S03", 11.6, dict(a3=.9, a4=6.9)), ("S04", 6.6, {}),
 ("S05", 5.4, dict(b1=1.5)), ("S06", 10.8, dict(b2=.45, b3=7.35)), ("S07", 4.4, dict(b4=.9)), ("S07b", 5.8, dict(b5=.4)), ("S08", 7.0, dict(c1=.5)), ("S09", 8.0, dict(c2=1.5)),
 ("S10", 7.0, dict(d1=2.0)), ("S11", 6.4, dict(d2=2.6)), ("S12", 4.6, dict(d3=.6)), ("S12b", 8.6, dict(d4=2.0)), ("S13", 3.4, dict(d5=.6)), ("S13b", 3.8, {}), ("S13c", 9.4, dict(d6=.6, d6b=3.7, d6c=6.7)),
 ("S14", 6.4, dict(d7=.3, d8=4.4)), ("S14b", 5.4, dict(d9=3.5)), ("S14c", 3.6, {}),
 ("S15", 6.8, dict(e1=.6)), ("S16", 7.8, {}), ("S18", 14.6, dict(e2=7.4, e3=10.9)), ("S19", 8.4, dict(e4=1.0)), ("S20", 3.6, {}), ("S21", 6.4, dict(e5=1.0)),
 ("S22", 2.6, {}), ("S22b", 6.2, dict(f1=1.6)), ("S23", 12.6, {}), ("S24", 12.4, dict(f2=.6, f3=5.7, f4=9.3)), ("S25a", 2.8, {}), ("S25", 4.2, {}), ("S25b", 4.6, {}), ("S25c", 3.0, {}), ("S26", 5.6, {}), ("S27", 13.4, dict(f5=6.5, f6=8.8)),
 ("S28", 5.4, {}), ("S29", 9.0, dict(g1=.5, g2=3.7)), ("S30", 9.4, dict(tp=2.2, g3=6.5)), ("S31", 4.6, {}), ("S32", 11.0, {}), ("S33", 8.6, {}), ("S33b", 5.0, {}),
 ("S34", 8.6, dict(i1=.7, i2=3.9)), ("S35", 5.0, dict(tp2=.95)), ("S36a", 6.8, dict(i3=.6)), ("S36b", 5.4, dict(i4=1.0)), ("S36d", 3.4, {}), ("S36c", 6.0, {}), ("S37", 7.6, dict(i5=.7)), ("S38", 11.4, dict(i6=1.0, i7=5.4)), ("S39", 8.6, {}),
]
FR = {s: int(round(d*FPS)) for s, d, _ in CUT}; T0 = {}; _f = 0
for s, d, _ in CUT: T0[s] = _f/FPS; _f += FR[s]
NF = _f; DUR = NF/FPS
def at(s, t=0.): return T0[s]+t
NAR = {k: T0[s]+o for s, d, n in CUT for k, o in n.items()}
TICK = T0["S26"] % 1.        # 벽시계의 초 간격: 자정 직전 초침과 맞물리게 전 구간 같은 박자
if __name__ == "__main__":
    print("total", DUR, "s =", f"{int(DUR//60)}:{DUR%60:04.1f}"); print({k: round(v, 2) for k, v in T0.items()})
    import soundfile as sf; E = []
    for k, t in sorted(NAR.items(), key=lambda a: a[1]): p = f"/tmp/claude-0/s/714883498024/scratchpad/a2/voice/{k if k != 'tp2' else 'tp'}.wav"; i = sf.info(p); E.append((k, t, t+i.frames/i.samplerate))
    for (a, s, e), (b, s2, e2) in zip(E, E[1:]):
        if s2-e < .35: print("tight", a, "->", b, round(s2-e, 2))
