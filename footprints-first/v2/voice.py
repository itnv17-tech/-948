"""내레이션: Kokoro-82M(Apache-2.0). 속삭임(nicole)과 또렷한 목소리(heart)를 섞은 한 사람의 목소리."""
import os, sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from script import LINES
KO = os.environ.get("KOKORO", "/tmp/claude-0/s/714883498024/scratchpad/ko"); OUT = os.environ.get("VOICE", "/tmp/claude-0/s/714883498024/scratchpad/a2/voice")
SPEED = {"a1": .80, "a4": .76, "b5": .78, "c2": .76, "d4": .76, "d6b": .78, "d6c": .74, "d9": .76, "e2": .80, "e3": .74, "e4": .80, "f4": .78, "f5": .74, "f6": .78, "g3": .74, "tp": .74, "i1": .76, "i4": .78, "i6": .78, "i7": .76}
SAY = {"b5": "Fifty four centimetres. Five toes. No shoe.", "d9": "I did the sum. ... Midnight.", "e5": "The toes were pointing away from me. ... It was coming backward.", "e1": "At eleven, I decided it was only the wind. ... I went out to prove it."}
def trim(x, sr):
    e = np.convolve(np.abs(x), np.ones(240)/240, "same"); i = np.nonzero(e > e.max()*.015)[0]; a, b = max(0, i[0]-int(.03*sr)), min(len(x), i[-1]+int(.12*sr)); x = x[a:b].copy(); n = int(.04*sr); x[:n//4] *= np.linspace(0, 1, n//4); x[-n:] *= np.linspace(1, 0, n); return x
if __name__ == "__main__":
    k = Kokoro(f"{KO}/model.onnx", f"{KO}/voices.bin"); v = (.6*k.get_voice_style("af_nicole")+.4*k.get_voice_style("af_heart")).astype(np.float32); os.makedirs(OUT, exist_ok=True); tot = 0
    for i, en, ko in LINES:
        if len(sys.argv) > 1 and i not in sys.argv[1:]: continue
        x, sr = k.create(SAY.get(i, en), voice=v, speed=SPEED.get(i, .84), lang="en-us"); x = trim(x, sr); x *= .1/np.sqrt((x[np.abs(x) > .01]**2).mean()); x = x*min(1, .95/np.abs(x).max()); sf.write(f"{OUT}/{i}.wav", x, sr); tot += len(x)/sr; print(i, round(len(x)/sr, 2), end="  ")
    print("\ntotal", round(tot, 1))
