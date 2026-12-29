"""본 렌더링: 조각 단위로 나눠 여러 프로세스가 처리. python render.py <출력폴더>"""
import os, sys, subprocess, cv2, numpy as np
import shots as S
out = sys.argv[1]; os.makedirs(out, exist_ok=True); tb, N = S.table(); CH = 48
for k in range(0, N, CH):
    p = f"{out}/{k:05d}"
    if os.path.exists(p+".mkv"): continue
    try: os.close(os.open(p+".lock", os.O_CREAT | os.O_EXCL))
    except FileExistsError: continue
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x804", "-r", "24", "-i", "-", "-threads", "1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", p+".tmp.mkv"], stdin=subprocess.PIPE)
    for i in range(k, min(N, k+CH)): ff.stdin.write(cv2.resize(S.frame(i, tb), (1920, 804), interpolation=cv2.INTER_CUBIC).tobytes())
    ff.stdin.close()
    if ff.wait() == 0: os.replace(p+".tmp.mkv", p+".mkv"); print(k, flush=True)
