"""重狮鼓（full.py 的第一步）：鼓从 B 站 BV1rmnnzYESN量；锣、镲、碰槌用 scripts/lion_dance.py 的。
    python3 scripts/lion_dance_full/heavy.py [低音增益 dB]
低音（160 Hz 以下）不照抄：录音的压限把每一击头 0.3 秒的低音压掉了，这里按压限放开以后（0.3 秒处）的电平、照衰减推回起音。"""
import sys, os, json, shutil, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); H = os.path.join(os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples")), "lion-dance-full", "lion-dance-heavy")
import numpy as np, subprocess
import lion_dance as l
from scipy.io import wavfile
from scipy.signal import butter, sosfiltfilt
SR = 48000; LOW = float(sys.argv[1]) if len(sys.argv) > 1 else 0.
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "狮鼓全套打法.m4a"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def bp(x, a, b=None): return sosfiltfilt(butter(4, a if b is None else [a, b], "highpass" if b is None else "bandpass", fs=SR, output="sos"), x)
def on(a):
    s = bp(x, 1500)[int((a - .05) * SR):int((a + .05) * SR)]; e = np.convolve(s ** 2, np.ones(48) / 48, "same"); return a - .05 + np.argmax(e > .1 * e.max()) / SR
def top(a, end, hp, total=None, hit=1.35):
    """一击里 hp 以上的部分；起音被削平了，头 4 毫秒抬一点。"""
    o = on(a); s = bp(x, hp)[int((o - .002) * SR):int(end * SR)].copy(); s[:96] *= np.linspace(0, 1, 96); t = np.arange(len(s)) / SR; s *= 1 + (hit - 1) * np.exp(-(t / .004) ** 2)
    return l.ring_on(s, 1200, 40, total, .05, longest=1.2) if total else s
def low(modes, total):
    """(频率, 起音处 dB, 60 dB 衰减秒数)，几毫秒内起来。"""
    t = np.arange(int(total * SR)) / SR
    return sum(2 ** .5 * 10 ** ((d + LOW) / 20) * np.sin(2 * np.pi * f * t) * 10 ** (-3 * t / r) for f, d, r in modes) * (1 - np.exp(-t / .003))
def add(a, b): y = np.zeros(max(len(a), len(b))); y[:len(a)] += a; y[:len(b)] += b; return y
HEART = ((38, -8, 1.8), (55, -8, 1.6), (85, -4, 1.3), (110, -5, 1.2), (144, -5, .9), (178, -7, .8), (240, -8, .6))
MUTED = ((38, -16, .5), (55, -14, .5), (85, -8, .7), (110, -9, .6), (144, -8, .5))
def soften(y, tilt, gain):
    f = np.maximum(np.fft.rfftfreq(len(y), 1 / SR), 1); return np.fft.irfft(np.fft.rfft(y) * 10 ** ((tilt * np.clip(np.log2(f / 150), 0, 6) + gain) / 20), len(y))
def hits():
    h = add(top(30.96, 31.33, 160, 1.4), low(HEART, 2.2)); g = add(top(1.53, 1.95, 160, 1.4), low(HEART, 2.2))
    yield from (("heart", .30, soften(g, -3, -13)), ("heart", .62, soften(g, -1.2, -5)), ("heart", .95, h))          # 录音里都是重打：轻的是更暗更小的同一下
    m = add(top(24.0, 24.60, 125), low(MUTED, .9)); yield from (("pressed", .45, soften(m, -2, -9)), ("pressed", .95, m))
    yield from (("rim", .60, top(.90, 1.10, 250)), ("rim", .95, top(1.11, 1.51, 250)))
    for n, v, y in l.hits():
        if n not in ("lion_drum", "lion_drum_2", "drum_rim"): yield n, v, y * 2.2   # 不提的话被这面大鼓盖住：照两段真合奏里镲和鼓身的比例
K = {n: v for n, v in l.PIECES.items() if n not in ("lion_drum", "lion_drum_2", "drum_rim")}; K.update(heart=(36, "狮鼓（鼓心）"), rim=(37, "敲鼓边"), pressed=(38, "狮鼓（手按着打）"))
C = dict(l.CHOKES, pressed=[36])
w = os.path.join(H, "hits"); shutil.rmtree(w, ignore_errors=True); os.makedirs(w); A = list(hits()); pk = max(abs(y).max() for *_, y in A); print("最响 %.2f" % pk)
for n, v, y in A:
    y = y.copy(); y[-2400:] *= np.linspace(1, 0, 2400); y = np.r_[np.zeros(96), y]; y = np.r_[y, np.zeros(max(0, SR - len(y)))]; assert np.isfinite(y).all(); wavfile.write(os.path.join(w, "%d_%s_v%.2f.wav" % (K[n][0], n, v)), SR, (y / pk * .9).astype(np.float32))
json.dump({"pieces": {n: dict(key=k, zh=z, **({} if n in ("heart", "pressed") else {"shimmer": True}), **({"chokes": C[n]} if n in C else {})) for n, (k, z) in K.items()}}, open(os.path.join(w, "kit.json"), "w"), ensure_ascii=False)
o = os.path.join(H, "lion-dance-heavy.yinse.json"); print(l.z.muser("yinse", "extract", "--kit", w, "-o", o, "--name", "Lion-dance percussion, heavy drum (local)")); print("\n".join(q[:110] for q in l.z.muser("yinse", "compare", o, w).splitlines() if any(k in q for k in ("heart", "pressed", "rim", "mean"))))
