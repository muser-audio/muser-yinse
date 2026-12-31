"""舞狮（醒狮）锣鼓全套 kit/cloudbeer/lion-dance-full：大小两面鼓 + 高边锣两面 + 广钹、大钹，键位尽量靠 GM。
    python3 scripts/lion_dance_full/heavy.py && python3 scripts/lion_dance_full/mid.py && python3 scripts/lion_dance_full/full.py && python3 scripts/index.py
录音（视频的音轨，不在仓库里）放在 $SAMPLES/lion-dance-full/lion-dance-{heavy,mid,full}，文件名见各脚本；鼓槌来自 scripts/lion_dance.py 的 Freesound 录音。"""
import os, sys, json, glob, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); H = os.path.join(os.path.expanduser(os.environ.get("SAMPLES", "~/Music/Samples")), "lion-dance-full", "lion-dance-full")
import numpy as np, sfzlib as z
from scipy.io import wavfile
SR = 48000
P = [("lion-dance-heavy", "heart", "big_drum", 35, "大狮鼓（鼓心）"), ("lion-dance-mid", "drum", "drum", 36, "狮鼓（鼓心）"), ("lion-dance-mid", "rim", "rim", 37, "敲鼓边"),
     ("lion-dance-mid", "rimshot", "rimshot", 38, "狮鼓（连边带皮）"), ("lion-dance-mid", "sticks", "sticks", 39, "鼓槌相碰"), ("lion-dance-mid", "shell", "shell", 40, "敲鼓身"),
     ("lion-dance-mid", "drum_off", "drum_off", 41, "狮鼓（偏外）"), ("lion-dance-heavy", "pressed", "big_drum_pressed", 43, "大狮鼓（手按着打）"),
     ("bo", "cymbals_muted", "cymbals_muted", 42, "广钹（闷）"), ("bo", "cymbals_2_muted", "cymbals_2_muted", 44, "大钹（闷）"), ("bo", "cymbals", "cymbals", 49, "广钹"),
     ("luo", "gong", "gong", 53, "高边锣"), ("luo", "gong_muted", "gong_muted", 54, "高边锣（按住）"), ("bo", "cymbals_2", "cymbals_2", 57, "大钹"), ("luo", "big_gong", "big_gong", 51, "大高边锣（40 公分）"), ("luo", "big_gong_muted", "big_gong_muted", 52, "大高边锣（按住）"), ("bo", "cymbals_rub", "cymbals_rub", 46, "广钹（两片相磨）")]
CHOKES = dict(big_drum_pressed=[35], cymbals_muted=[49, 46], cymbals_2_muted=[57], gong_muted=[53], big_gong_muted=[51]); NOSHIM = tuple(os.environ.get("NOSHIM", "").split()); DRUMS = ("big_drum", "drum", "rimshot", "drum_off", "big_drum_pressed")
def hits(kit, piece):
    if kit == "luo": return [(v, np.r_[y, np.zeros(max(0, SR - len(y)))] * LUO) for v, y in GONG[piece]]
    if kit == "bo": return [(v, np.r_[y, np.zeros(max(0, SR - len(y)))] * BO) for v, y in CYM[piece]]
    return [(f.rsplit("_v", 1)[1][:-4], wavfile.read(f)[1].astype(float)) for f in sorted(glob.glob(os.path.join(H, "..", kit, "hits", "[0-9][0-9]_%s_v?.??.wav" % piece)))]
# 钹：B 站 BV1gA411Y74s（香港中乐团示范，字幕“廣鈸 Lion Cymbals”和“大鈸”）
import lion_dance as l, subprocess
from scipy.signal import butter, sosfiltfilt
rms = lambda y: np.sqrt(np.mean(y[:int(.6 * SR)] ** 2))
def settle(y):
    """82 秒那一下打完两片还贴着蹭，高频半秒不落，连着打就成一片丝丝声：照真舞狮合奏（712299，scripts/lion_dance.py 量的）里镲各频段每秒落多少压下去。"""
    e = (0, 1500, 3000, 6000, 9000, 24000); want = (22, 32, 42, 70, 100); t = np.arange(len(y)) / SR; S = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / SR); out = np.zeros(len(y))
    for a, b, w in zip(e[:-1], e[1:], want):
        q = np.fft.irfft(S * ((f >= a) & (f < b)), len(y)); r = lambda u, v: 10 * np.log10(np.mean(q[int(u * SR):int(v * SR)] ** 2) + 1e-14)
        have = max(0, (r(.05, .15) - r(.40, .50)) / .35); k = max(0, w - have); fall = np.where(t < .5, k * np.maximum(0, t - .05), k * .45 + .3 * k * (t - .5)); print("  %5d Hz 以上：录音每秒落 %.0f，再压 %.0f dB" % (a, have, k)); out += q * 10 ** (-fall / 20)
    return out
def cymbals():
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "香港中乐团-钹类.m4a"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); x = sosfiltfilt(butter(3, 150, "highpass", fs=SR, output="sos"), x)
    def cut(a, sec, fade=.05): o = l.onset(x, a); s = x[int((o - .002) * SR):int((o + sec) * SR)].copy(); s[:96] *= np.linspace(0, 1, 96); n = int(fade * SR); s[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; return s
    def dark(y, tilt, gain): f = np.maximum(np.fft.rfftfreq(len(y), 1 / SR), 1); return np.fft.irfft(np.fft.rfft(y) * 10 ** ((tilt * np.clip(np.log2(f / 2000), -1, 2.6) + gain) / 20), len(y))
    lion = l.ring_on(cut(82.09, 1.2, .002), 6000, 110, 3.5, .9, clamp=(2., 6.)); big = cut(66.42, 4.6, .6)              # 广钹 1.2 秒后被下一击盖住：用它自己的分音接下去
    lion = settle(lion)
    out = {"cymbals": [("0.35", dark(lion, -3, -14)), ("0.65", dark(lion, -1.5, -6)), ("0.95", lion)], "cymbals_2": [("0.35", dark(big, -3, -14)), ("0.65", dark(big, -1.5, -6)), ("0.95", big)],   # 轻的没有录音：更小更暗的同一下
           "cymbals_2_muted": [("0.60", cut(60.55, .2)), ("0.95", cut(60.98, .37))], "cymbals_rub": [("0.80", cut(87.80, 2.4, .4))]}
    # 广钹换成抖音 7598474766379029477（玖韵乐器，海鸥 33 公分）：中、重是真打的，最轻那层是中等那一下调小调暗
    def load(n): y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, n), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); return sosfiltfilt(butter(3, 150, "highpass", fs=SR, output="sos"), y)
    x = load("广钹33公分.m4a"); mid = cut(5.27, .64, .12); new = [("0.35", dark(mid, -2, -8)), ("0.65", mid), ("0.95", cut(9.99, 1.7, .5))]
    g = rms(out["cymbals"][-1][1]) / rms(new[-1][1]); out["cymbals"] = [(v, q * g) for v, q in new]      # 最重的一下和原来一样响
    out["cymbals_muted"] = [(v, l.damp(y, .06, 170, .35)) for v, y in out["cymbals"]]                                      # 广钹没有单独的闷击：照大钹闷击的快慢压住
    return out
# 锣：抖音 7657098156932951656（唐乐士青铜坊，31 公分青铜高边锣），12.14 秒那一下，后面响了 6 秒没有别的声音
def gongs():
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "高边锣31公分.m4a"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); x = sosfiltfilt(butter(3, 120, "highpass", fs=SR, output="sos"), x)
    o = l.onset(x, 12.14); s = x[int((o - .002) * SR):int((o + 5) * SR)].copy(); s[:96] *= np.linspace(0, 1, 96); n = int(.8 * SR); s[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; t = np.arange(len(s)) / SR
    hum = sosfiltfilt(butter(2, [190, 220], "bandpass", fs=SR, output="sos"), s); s += hum * (10 ** (-np.minimum(20 * t / 2.2 + 14 * t, 60) / 20) - 1)      # 205 Hz 那条线录音里越响越大（手机自动增益），压回去让它往下落
    f = np.maximum(np.fft.rfftfreq(len(s), 1 / SR), 1); soft = np.fft.irfft(np.fft.rfft(s) * 10 ** ((-2.5 * np.clip(np.log2(f / 600), 0, 4) - 6) / 20), len(s))   # 轻的没有录音：更小更暗的同一下
    # 大锣：抖音 7017579961825430792（民间青铜乐器，40 公分），1 号锣 9.79 秒那一下，2.6 秒后被放下；自动增益把尾巴抬平了，每秒压回 8 dB，后面用它自己的分音接
    b = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "高边锣40公分.wav"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); b = sosfiltfilt(butter(3, 110, "highpass", fs=SR, output="sos"), b)
    o = l.onset(b, 9.79); g = b[int((o - .002) * SR):int((o + 2.5) * SR)].copy(); g[:96] *= np.linspace(0, 1, 96); g *= 10 ** (-8 * np.arange(len(g)) / SR / 20); g = l.ring_on(g, 6000, 110, 5., 2.2, clamp=(2., 6.)); n = int(.8 * SR); g[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; g *= rms(s) / rms(g)
    f = np.maximum(np.fft.rfftfreq(len(g), 1 / SR), 1); gs = np.fft.irfft(np.fft.rfft(g) * 10 ** ((-2.5 * np.clip(np.log2(f / 600), 0, 4) - 6) / 20), len(g))
    # 高边锣换成抖音 7443702528295963964（8号仔精品，E2）：16.36 秒敲开（1.25 秒后被手按住，用它自己的分音接下去），4.53 秒是真的敲完就按住
    e = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(H, "高边锣E2-有止音.m4a"), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float); e = sosfiltfilt(butter(3, 110, "highpass", fs=SR, output="sos"), e)
    def e2(a, sec): o = l.onset(e, a); y = e[int((o - .002) * SR):int((o + sec) * SR)].copy(); y[:96] *= np.linspace(0, 1, 96); return y
    def quiet(y): f = np.maximum(np.fft.rfftfreq(len(y), 1 / SR), 1); return np.fft.irfft(np.fft.rfft(y) * 10 ** ((-2.5 * np.clip(np.log2(f / 600), 0, 4) - 6) / 20), len(y))   # 轻的没有录音：更小更暗的同一下
    s2 = l.ring_on(e2(16.36, 1.22), 6000, 110, 3.5, .5, clamp=(.8, 3.)); n = int(.8 * SR); s2[-n:] *= np.cos(np.linspace(0, np.pi / 2, n)) ** 2; m2 = e2(4.53, .33); m2[-960:] *= np.linspace(1, 0, 960); k = rms(s) / rms(s2); s2, m2 = s2 * k, m2 * k
    s, soft = s2, quiet(s2)
    out = {"gong": [("0.55", soft), ("0.95", s)], "big_gong": [("0.55", gs), ("0.95", g)]}
    for k in ("gong", "big_gong"): out[k + "_muted"] = [(v, l.damp(y, .05, 130, .6)) for v, y in out[k]]                  # 按住：照真合奏里手按锣的快慢
    out["gong_muted"] = [("0.55", quiet(m2)), ("0.95", m2)]                                                          # 高边锣的止音是真录音
    return out
CYM = cymbals(); BO = 1.; BO = rms(hits("lion-dance-mid", "cymbals")[-1][1]) / rms(CYM["cymbals"][-1][1])   # 整套钹跟着旧的广钹定音量，几种打法之间的轻重是录音里的
GONG = gongs(); LUO = rms(hits("lion-dance-mid", "gong")[-1][1]) / rms(GONG["gong"][-1][1])
big = rms(hits("lion-dance-mid", "drum")[-1][1]) / rms(hits("lion-dance-heavy", "heart")[-1][1]) * 10 ** (2 / 20)   # 大鼓比中号鼓重 2 dB：低音本来就不容易听见
A = [(k, n, v, y * (big if kit.endswith("heavy") else 1)) for kit, old, n, k, _ in P for v, y in hits(kit, old)]; assert {n for _, n, *_ in A} == {p[2] for p in P}
w = os.path.join(H, "hits"); shutil.rmtree(w, ignore_errors=True); os.makedirs(w); pk = max(abs(y).max() for *_, y in A)
for k, n, v, y in A: wavfile.write(os.path.join(w, "%d_%s_v%s.wav" % (k, n, v)), SR, (y / pk * .9).astype(np.float32))
json.dump({"pieces": {n: dict(key=k, zh=c, **({} if n in DRUMS + NOSHIM else {"shimmer": True}), **({"chokes": CHOKES[n]} if n in CHOKES else {})) for _, _, n, k, c in P}}, open(os.path.join(w, "kit.json"), "w"), ensure_ascii=False)
o = os.path.join(z.ROOT, "instruments", "kit", "cloudbeer", "lion-dance-full", "lion-dance-full.yinse.json"); os.makedirs(os.path.dirname(o), exist_ok=True); z.muser("yinse", "extract", "--kit", w, "-o", o, "--name", "Lion-dance percussion: big and mid drum, gongs, cymbals")
d = json.load(open(o)); got = {p["name"]: (p["keys"], p.get("chokes")) for p in d["pieces"]}; assert len({k for ks, _ in got.values() for k in ks}) == len(P) and all(got[n][1] for n in CHOKES); print("\n".join(l[:75] for l in z.muser("yinse", "compare", o, w).splitlines()))
