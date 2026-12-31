"""中号鼓（full.py 的第二步）：B 站 BV14E411g7y6里空得开的单击，直接剪，尾巴和轻重都是原来的。锣、镲、碰槌用 scripts/lion_dance.py 的。
    python3 scripts/lion_dance_full/mid.py"""
import sys, os, json, shutil, subprocess
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); H = os.path.join(os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples")), "lion-dance-full", "lion-dance-mid")
import numpy as np, lion_dance as l
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
SR = 48000; METAL = 3.1   # 照两段真合奏里镲和鼓的比例
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "中国大鼓Solo.m4a"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); x = np.r_[np.zeros(4800), x]   # 头一击在 0.09 秒，前面补 0.1 秒
hs = sosfiltfilt(butter(2, 1500, "highpass", fs=SR, output="sos"), x)
def on(a): s = hs[int((a - .04) * SR):int((a + .04) * SR)]; e = np.convolve(s ** 2, np.ones(48) / 48, "same"); return a - .04 + np.argmax(e > .1 * e.max()) / SR
def cut(a, sec, hp=45):
    a += .1
    o = on(a); s = sosfiltfilt(butter(3, hp, "highpass", fs=SR, output="sos"), x[int((o - .1) * SR):int((o + sec) * SR)])[int(.098 * SR):].copy(); s[:96] *= np.linspace(0, 1, 96)
    n = int(.25 * SR if sec > .8 else .06 * SR); s[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; return s
T = {"drum_off": ((.35, .08, 1.6), (.95, 120.58, 1.0)), "drum": ((.20, 25.29, 1.40), (.45, 26.71, 1.20), (.95, 128.12, 2.4)), "rim": ((.60, 29.03, .90), (.95, 32.29, .55)), "rimshot": ((.95, 126.40, 1.6),), "shell": ((.60, 95.45, .34), (.95, 94.78, .65))}
K = {n: v for n, v in l.PIECES.items() if n not in ("lion_drum", "lion_drum_2", "drum_rim")}; K.update(drum_off=(41, "鼓面偏外"), drum=(36, "鼓心"), rim=(37, "敲鼓边"), rimshot=(38, "连边带皮"), shell=(40, "敲鼓身"))
A = [(n, v, cut(a, s, 45 if n in ("drum", "drum_off", "rimshot") else 250)) for n, q in T.items() for v, a, s in q] + [(n, v, y * METAL) for n, v, y in l.hits() if n in K]
w = os.path.join(H, "hits"); shutil.rmtree(w, ignore_errors=True); os.makedirs(w); pk = max(abs(y).max() for *_, y in A)
for n, v, y in A:
    y = np.r_[np.zeros(96), y]; y = np.r_[y, np.zeros(max(0, SR - len(y)))]; assert np.isfinite(y).all(); wavfile.write(os.path.join(w, "%d_%s_v%.2f.wav" % (K[n][0], n, v)), SR, (y / pk * .9).astype(np.float32))
for tag, dr in (("", False),):
    json.dump({"pieces": {n: dict(key=k, zh=z, **({"shimmer": True} if dr or n not in ("drum", "drum_off", "rimshot") else {}), **({"chokes": l.CHOKES[n]} if n in l.CHOKES else {})) for n, (k, z) in K.items()}}, open(os.path.join(w, "kit.json"), "w"), ensure_ascii=False)
    o = os.path.join(H, "lion-dance-mid%s.yinse.json" % tag); l.z.muser("yinse", "extract", "--kit", w, "-o", o, "--name", "Lion-dance percussion, mid drum (local)"); print(tag); print("\n".join(q[:125] for q in l.z.muser("yinse", "compare", o, w).splitlines() if any(k in q for k in ("drum", "rim", "shell", "mean spec"))))
