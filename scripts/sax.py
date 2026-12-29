#!/usr/bin/env python3
"""四支 MTG 萨克斯 → 爵士吹法。

    python3 scripts/sax.py <目录>      # 目录里是 ten / alt / bar / sop.yinse.json：muser yinse extract --held 从 MTG 单音录音提取的

MTG 的单音是古典式的直音，话筒也闷：和近录的爵士独奏比，2.5 kHz 以上的泛音少 8–17 dB，气声少 8–12 dB，次中音 / 中音收音拖 0.19 秒（房间的余音）。
从第一次提取的表（BASE 那个提交）出发，只改这几样，目标数是从独奏录音量的（Freesound 620500、187099、416063；揉音量自 Coleman Hawkins 1934 年的唱片；
这些录音只用来量，表里没有它们的数据）：高次泛音、气声、收音、揉音（先直后揉）、音高的浮动；起音的那口气（puff）是 MTG 录音自己的。"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "b1ac3f4"
SAX = {"ten": "tenor-sax", "alt": "alto-sax", "bar": "baritone-sax", "sop": "soprano-sax"}
LEVEL = {"ten": 0.0, "alt": 0.0, "bar": 0.0, "sop": 0.0}                       # 改完以后补多少 dB，参考乐句和原来一样响
HZ = [350, 630, 980, 1430, 2060, 2960, 4180, 5900, 8400]                      # 量泛音包络的频带的中心
LOUD = [-6, -7, -9, -11, -12, -11, -16, -22, -27]                             # 重吹时各频带占整个音多少 dB
SOFT = [-4, -6, -9, -11, -14, -15, -21, -27, -33]
AIR_LOUD = [-70, -60, -46, -42, -40, -34, -36, -39, -43, -49]                 # 泛音之间的气声占整个音多少 dB，按表的 bands
AIR_SOFT = [-60, -50, -38, -34, -32, -27, -29, -32, -36, -42]                 # 轻吹带气（subtone）


def bands(notes, i):
    """这一层各音平均下来的泛音包络（dB，相对整个音）。"""
    e = np.zeros(len(HZ)); edge = np.sqrt(np.array(HZ[:-1]) * HZ[1:]); edge = np.r_[250, edge, 10000]
    for n in notes:
        a = np.array(n["layers"][min(i, len(n["layers"]) - 1)]["partials"]) ** 2; f = n["hz"] * np.arange(1, len(a) + 1)
        e += np.histogram(f, edge, weights=a / a.sum())[0]
    return 10 * np.log10(e / len(notes) + 1e-9)


def convert(key, src):
    path = "instruments/blow/mtg/%s/%s.yinse.json" % (SAX[key], SAX[key])
    t = json.loads(subprocess.check_output(["git", "show", BASE + ":" + path], cwd=ROOT))
    new = {n["pitch"]: n for n in json.load(open(os.path.join(src, key + ".yinse.json")))["notes"]}
    count = max(len(n["layers"]) for n in t["notes"]); own = [bands(t["notes"], i) for i in range(count)]
    for n in t["notes"]:
        for i, l in enumerate(n["layers"]):
            x = 1.0 if count == 1 else i / (count - 1)                          # 0 最轻的一层 … 1 最重的
            a = np.array(l["partials"]); total = np.sum(a ** 2); f = n["hz"] * np.arange(1, len(a) + 1)
            want = np.array(SOFT) * (1 - x) + np.array(LOUD) * x
            gain = np.clip(want - own[min(i, count - 1)], 0, 20); gain[:4] = 0    # 1.7 kHz 以下是这支萨克斯自己的，不动
            g = 10 ** (np.interp(np.log(f), np.log(HZ), gain) / 20)
            a *= g; a *= np.sqrt(total / np.sum(a ** 2)); l["partials"] = [float("%.3g" % v) for v in a]
            # 起音那一下的气：MTG 录音自己的，按泛音总量搬过来
            m = new[n["pitch"]]["layers"]; m = m[min(i, len(m) - 1)]
            if m.get("puff"):
                s = np.sqrt(total / np.sum(np.array(m["partials"]) ** 2)); l["puff"] = [float("%.3g" % (v * s)) for v in m["puff"]]; l["puff_shape"] = m["puff_shape"]
            air = np.array(AIR_SOFT) * (1 - x) + np.array(AIR_LOUD) * x
            l["noise"] = [float("%.3g" % max(v, np.sqrt(total / 2 * 10 ** (d / 10)))) for v, d in zip(l["noise"], air)]
            l["sway"] = [v for k in range(1, 25) for v in (0.15, round(-min(0.15 * k, 1.2), 2), 0.1, 0.0)]   # 揉音带着音色走（照 VCSL 揉音次中音量到的样子）
    t["release_s"] = min(t["release_s"], 0.045)
    t.update(vibrato_cents=30.0, vibrato_hz=5.5, vibrato_delay_s=0.25, vibrato_ramp_s=0.6)
    t["wobble"].update(cents=2.6)
    t["level_db"] = round(t["level_db"] + LEVEL[key], 1)
    head = {k: t.pop(k) for k in ("bands", "notes")}; t.update(head)
    json.dump(t, open(os.path.join(ROOT, path), "w"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    for k in SAX: convert(k, sys.argv[1])
