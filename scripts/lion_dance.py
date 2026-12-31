#!/usr/bin/env python3
"""舞狮（醒狮）锣鼓：从三段真的舞狮合奏里拆出单击，做成 kit/freesound/lion-dance。

    python3 scripts/lion_dance.py             # KEEP=1 单击的录音留着（对比用）

录音（Freesound 的试听版 mp3，按编号命名）放在 $SAMPLES/freesound/lion-dance：712299（bobbers0n，CC0）、786494（YouMightLikeThis，CC BY 4.0）、
725104（kevp888，CC BY 4.0，只用头 14 秒）。

没有人逐下录过舞狮的锣和镲，只有合奏，所以：
- 鼓、敲边、碰槌、锣：挑旁边没有别的声音的那一下，剪到下一击之前；后面被盖住的尾巴用这一击自己的分音（ESPRIT）接下去。
- 镲：每一下都和鼓、锣叠着。每个三分之一倍频程取频点的中位数（锣那几条线就不算进去），八到十下对齐平均，减掉单独一下鼓，再照这些起伏用密集分音加噪声做回来。
"""
import datetime, json, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt, iirnotch, resample_poly, sosfiltfilt, stft
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sfzlib as z

SR = 48000
SPEC = "kit/freesound/lion-dance"
BANDS = 1000 * 2 ** (np.arange(-2, 12) / 3)                                    # 镲：630 Hz 到 12.7 kHz
GONG_LINES = (484, 539, 565, 717, 1066, 1339)                                  # 712299 的鼓下面还响着的锣
# 每段录音里镲打得完整的几下、只有鼓的两下（秒）
CLASH = {712299: ((.87, .56, 3.87, 4.09, 5.42, 6.0, 6.29, 6.57), (1.29, 5.22)),
         786494: ((5.82, 6.17, 6.5, 6.84, 7.17, 7.52, 8.87, 9.88, 11.23, 12.55), (1.08, 4.58))}
PIECES = dict(lion_drum=(36, "狮鼓"), drum_rim=(37, "敲鼓边"), lion_drum_2=(38, "狮鼓（第二面，更亮）"), sticks=(39, "鼓槌相碰"),
              cymbals_muted=(42, "大镲（闷）"), cymbals_2_muted=(44, "大镲第二副（闷）"), cymbals=(49, "大镲"),
              gong=(53, "高边锣"), gong_muted=(54, "高边锣（按住）"), cymbals_2=(57, "大镲第二副"))
CHOKES = dict(cymbals_muted=[49], cymbals_2_muted=[57], gong_muted=[53])


def read(i):
    path = os.path.join(z.SAMPLES, "freesound", "lion-dance", "%d.mp3" % i)
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)


def onset(x, a):
    s = x[int((a - .04) * SR):int((a + .04) * SR)]; e = np.convolve(s ** 2, np.ones(48) / 48, "same"); return a - .04 + np.argmax(e > .15 * e.max()) / SR


def cut(x, a, b, low, notch=()):
    """从 a 附近的起音剪到 b 秒，去掉 low Hz 以下和 notch 那几条线。"""
    a = onset(x, a); s = sosfiltfilt(butter(4, low, "highpass", fs=SR, output="sos"), x[int((a - .05) * SR):int(b * SR)])
    for f in notch: s = filtfilt(*iirnotch(f, 25, SR), s)
    s = s[int(.048 * SR):]; s[:96] *= np.linspace(0, 1, 96); return s


def ring_on(s, fmax, k, total, skip, longest=None, clamp=None):
    """这一击被下一击盖住以后的部分：从 skip 秒起量它的分音，按各自的衰减接下去。"""
    q = 8 if fmax < 2500 else 4; sr = SR // q; d = resample_poly(sosfiltfilt(butter(4, fmax, fs=SR, output="sos"), s), 1, q)[int(skip * sr):-int(.004 * sr)]
    n = len(d); u = np.linalg.svd(np.lib.stride_tricks.sliding_window_view(d, n // 2).T, full_matrices=False)[0][:, :k]
    p = np.linalg.eigvals(np.linalg.lstsq(u[:-1], u[1:], rcond=None)[0]); p = p[(abs(p) < .99995) & (abs(p) > .9)]
    a = np.linalg.lstsq(p[None, :] ** np.arange(n)[:, None], d.astype(complex), rcond=None)[0]; t60 = -3 / np.log10(abs(p)) / sr
    if clamp: p = p / abs(p) * 10 ** (-3 / (np.clip(t60, *clamp) * sr))        # 锣：窗太短，单根的衰减量不准，限在合理的范围
    else: p, a = p[t60 < longest], a[t60 < longest]
    t = np.arange(int(total * SR)) / SR - skip; y = sum((aa * np.exp(np.log(pp) * sr * np.maximum(t, 0))).real for pp, aa in zip(p, a)) * (t >= 0)
    x = np.zeros(len(t)); x[:len(s)] = s; e = len(s) - int(.004 * SR); w = int(.03 * SR); g = np.zeros(len(t)); g[:e - w] = 1; g[e - w:e] = np.cos(np.linspace(0, np.pi / 2, w)) ** 2
    return x * g + y * (1 - g)


def levels(x, a, length):
    """每个频带的起伏（功率，-0.05 秒起每 2.5 毫秒一格）：频带里频点的中位数，单根的线不影响它。"""
    f, t, s = stft(x[int((a - .05) * SR):int((a + length) * SR)], SR, nperseg=1024, noverlap=1024 - 120, boundary=None, padded=False); p = abs(s) ** 2; out = []
    for c in BANDS: m = (f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6)); out.append(np.median(p[m], 0) / .693 * max(1, m.sum()))
    return t - .05, np.array(out)


def cymbals(x, i, rng, total=1.6):
    def mean(times, length):
        q = [levels(x, onset(x, a), length) for a in times]; m = min(e.shape[1] for _, e in q); return q[0][0][:m], np.mean([10 * np.log10(e[:, :m] + 1e-13) for _, e in q], 0)
    t, both = mean(CLASH[i][0], .26); td, drum = mean(CLASH[i][1], .16); p = 10 ** (both / 10)
    for k, d in enumerate(drum):                                               # 减掉鼓（后面盖住的部分按它的斜率接）
        d = np.r_[d, np.polyfit(td[td > .05], d[td > .05], 1)[0] * (t[len(d):] - td[-1]) + d[-5:].mean()]; p[k] = np.maximum(p[k] - 10 ** (d / 10), p[k] * 10 ** -1.2)
    p[:, t < -.012] = 0; at = np.arange(0, total, .0025); goal = []
    for e in 10 * np.log10(p + 1e-13):
        m = (t > .10) & (t < .235); slope, zero = np.polyfit(t[m], e[m], 1); g = np.interp(at - .012, t, e); late = at > .212
        g[late] = zero + slope * .2 + min(-25, slope) * .67 * (at[late] - .212); goal.append(g)   # 0.2 秒以后录音里被下一击盖住：照原来的斜率，慢三分之一（量不到，是估的）
    n = np.arange(int(total * SR)) / SR; noise = rng.standard_normal(len(n)); f = np.cumsum(rng.exponential(11, 900)) + 500; metal = np.zeros(len(n))
    for q in f[f < 9000]: metal += rng.lognormal(0, .8) * np.cos(2 * np.pi * q * n + rng.uniform(0, 2 * np.pi))
    metal *= np.sqrt(8500 / 24000) / metal.std(); up = 1 - np.exp(-n / .03); source = noise * (1 - .45 * up) + .8 * metal * up
    base = [sosfiltfilt(butter(6, [c * 2 ** (-1 / 6), c * 2 ** (1 / 6)], "bandpass", fs=SR, output="sos"), source if c < 8500 else noise) for c in BANDS]; fix = np.zeros(len(BANDS))
    for _ in range(4):
        y = sum(b * 10 ** ((np.interp(n, at, g) + c) / 20) for b, g, c in zip(base, goal, fix)); ty, e = levels(np.r_[np.zeros(int(.05 * SR)), y], .05, .24); w = (ty > .03) & (ty < .2)
        off = np.array([np.interp(ty[w] - .012, t, 10 * np.log10(q + 1e-13)) for q in p]) - 10 * np.log10(e[:, w] + 1e-13); fix += off.mean(1)
    print("  cymbals from %d: %.1f dB from the recording, 30-200 ms" % (i, abs(off).mean())); return y


def damp(x, after, db_per_s, length): return (x * 10 ** (-np.maximum(0, np.arange(len(x)) / SR - after) * db_per_s / 20))[:int(length * SR)]


def hits():
    """(件, 力度, 声音)。"""
    a, b, c = read(712299), read(786494), read(725104); rng = np.random.default_rng(7)
    for v, s, e in ((.70, 5.224, 5.41), (.95, 1.291, 1.485)): yield "lion_drum", v, ring_on(cut(a, s, e, 45, GONG_LINES), 1000, 40, 1.0, .012, 1.2)
    for v, s, e in ((.25, 10.707, 10.872), (.72, 4.577, 4.742), (.95, 1.085, 1.375)): yield "lion_drum_2", v, ring_on(cut(b, s, e, 45), 1200, 36, 1.0, .012, 1.5)
    for v, s, e, g in ((.60, 2.42, 2.70, .6), (.95, 5.78, 6.02, 1)): yield "drum_rim", v, cut(c, s, e, 350) * g
    for v, s, e, g in ((.60, .12, .30, 1), (.95, .56, .72, 1.6)): yield "sticks", v, cut(b, s, e, 350) * g
    for v, s, e, g in ((.60, 9.561, 9.86, 1.35), (.95, 8.194, 8.53, 2.4)):       # 话筒在鼓后面，锣录得轻：照 712299 里锣和鼓的比例提起来
        x = cut(b, s, e, 450); x = ring_on(x, 6000, 110, 3.0, len(x) / SR - .17, clamp=(.6, 2.6)) * g
        yield "gong", v, x; yield "gong_muted", v, damp(x, .05, 130, .6)         # 8.55 秒锣被手按住：653 Hz 那条线 0.15 秒落约 20 dB
    for i, x, name, g in ((712299, a, "cymbals", 1), (786494, b, "cymbals_2", 1.3)):
        y = cymbals(x, i, rng) * g; f = np.maximum(np.fft.rfftfreq(len(y), 1 / SR), 1); s = np.fft.rfft(y)
        for v, tilt, gain in ((.35, -3, -14), (.65, -1.5, -6), (.95, 0, 0)):      # 录音里只有重的：轻的是更小声、更暗（每倍频程）的同一下
            q = np.fft.irfft(s * 10 ** ((tilt * np.clip(np.log2(f / 2000), -1, 2.6) + gain) / 20), len(y)); yield name, v, q; yield name + "_muted", v, damp(q, .045, 220, .4)


def main():
    work = tempfile.mkdtemp(); count = 0
    for name, v, x in hits():
        x = x.copy(); x[-2400:] *= np.linspace(1, 0, 2400); x = np.r_[np.zeros(96), x]; x = np.r_[x, np.zeros(max(0, SR - len(x)))]; count += 1   # 不到一秒的补静音：响度按头 0.6 秒算
        assert np.isfinite(x).all() and .01 < abs(x).max() < 1, (name, v, abs(x).max()); wavfile.write(os.path.join(work, "%d_%s_v%.2f.wav" % (PIECES[name][0], name, v)), SR, x.astype(np.float32))
    json.dump({"pieces": {n: dict(key=k, zh=zh, **({} if n.startswith("lion_drum") else {"shimmer": True}), **({"chokes": CHOKES[n]} if n in CHOKES else {})) for n, (k, zh) in PIECES.items()}},
              open(os.path.join(work, "kit.json"), "w"), ensure_ascii=False)
    folder = os.path.join(z.ROOT, "instruments", SPEC); os.makedirs(folder, exist_ok=True); out = os.path.join(folder, "lion-dance.yinse.json"); en = "Lion-dance percussion: lion drums, high-edged gong, big cymbals"
    z.muser("yinse", "extract", "--kit", work, "-o", out, "--name", en); text = z.muser("yinse", "compare", out, work); print(text); kit = json.load(open(out))
    meta = dict(name="lion-dance", owner="freesound", zh="舞狮（醒狮）锣鼓：狮鼓、高边锣、大镲", family="kit",
                description="%s: %d pieces on keys 36-57, taken apart from recordings of real lion-dance troupes. The gong and the cymbals ring until their muted stroke." % (en, len(PIECES)),
                source=dict(title="Lion-dance performances on Freesound, taken apart for muser-yinse", url="https://freesound.org",
                            author="Freesound users bobbers0n (712299), YouMightLikeThis (786494), kevp888 (725104)", license="CC-BY-4.0"),
                extracted=dict(muser=z.muser("--version").split()[-1], date=str(datetime.date.today()), recordings=count, compare_db=float(re.search(r"mean spectral difference ([\d.]+) dB", text)[1]), kit_version=kit["version"],
                               command="python3 scripts/lion_dance.py  # muser yinse extract --kit",
                               notes="Two troupes: play 36 with 49 (712299, CC0) and 38 with 57 (786494, CC BY 4.0), or mix them; the gong (786494) serves both. Nobody has published single strokes of a lion-dance gong or cymbals under a free licence, so these come out of the ensemble."
                                     " Drums, rim (725104, CC BY 4.0), sticks and gong: strokes with nothing beside them, cut before the next stroke; the tail that the next stroke covers continues with the stroke's own partials."
                                     " Cymbals: the band levels of eight or ten clashes averaged, the gong's lines and the drum taken out, made again from dense partials and noise."
                                     " Estimated, not measured: the cymbals after 0.2 s, the gong after 0.3 s, the soft cymbal layers (the loud clash, quieter and darker) and the muted cymbals (the open ones damped)."
                                     " compare_db is against these single strokes, not against the ensemble."
                                     " Credit: \"Lion-dance percussion from Freesound: YouMightLikeThis, kevp888 (CC BY 4.0); bobbers0n (CC0)\"."))
    json.dump(meta, open(os.path.join(folder, "meta.json"), "w"), ensure_ascii=False, indent=2)
    if os.environ.get("KEEP"): print("single strokes kept in", work)
    else: shutil.rmtree(work)
    subprocess.run([sys.executable, os.path.join(z.ROOT, "scripts", "index.py")], check=True)


if __name__ == "__main__": main()
