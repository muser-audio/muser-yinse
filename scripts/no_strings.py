"""Struck and plucked things that have no strings: take out the ringing of other strings the extractor assumes, and the hum of the recording room.
没有弦的乐器：去掉提取时当成"其余琴弦跟着响"的那份，和录音室里的嗡声。

    python3 scripts/no_strings.py           # after extracting any of them again; doing it twice changes nothing
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
NOTE = " The hum of the recording room far below the note, and the ringing of other strings the extractor assumes, are taken out (scripts/no_strings.py)."
STRINGED = {"akai", "bengtnilsson", "grand-piano", "karoryfer", "meta", "washiyamagiken"}      # strike/<owner> that are all pianos
# 拇指琴的旁边几根簧片真的会跟着响：低处的留着，只去掉当成琴弦的那份
TINES = {"pluck/vcsl/kalimba-kenya", "pluck/vcsl/kalimba-tanzania", "pluck/vcsl/mbira-mavembe", "pluck/vcsl/mbira-nyamaropa"}


def stringless(rel):
    """strike/vcsl/marimba → True."""
    family, owner, name = rel.split("/") if rel.count("/") == 2 else (*rel.split("/"), "")
    return rel in TINES or family == "strike" and owner not in STRINGED and name != "cp80" and ("piano" not in name or name.startswith("tx81z") or name == "toy-piano")


def clean(t, hum=True):
    t["resonance"] = 0.0
    if not hum:
        return
    for n in t["notes"]:
        hz = 440 * 2 ** ((n["pitch"] - 69) / 12)
        n["partials"] = [p for p in n["partials"] if not (p["ratio"] < 0.45 and p["ratio"] * hz < 130)]
        for b in n["bands"]:
            if b["hz"] < 130 and b["hz"] < 0.45 * hz:
                b["t60"] = min(b["t60"], 0.3); b.pop("tail", None); b.pop("tail_t60", None)
    # a soft note that was nothing but hum: the tone of the next louder recording, as much softer as on the nearest key that has both
    top = lambda n: max(p["amp"] + p["fast_amp"] for p in n["partials"])
    at = {(n["pitch"], n["velocity"], n.get("articulation", "")): n for n in t["notes"]}
    for (k, v, a), n in at.items():
        if n["partials"]:
            continue
        for up in sorted(w for q, w, b in at if (q, b) == (k, a) and w > v and at[q, w, b]["partials"]):
            near = [q for q, w, b in at if (w, b) == (v, a) and at[q, w, b]["partials"] and at.get((q, up, a), n)["partials"]]
            if near:
                q = min(near, key=lambda q: abs(q - k)); g = top(at[q, v, a]) / top(at[q, up, a])
                n["partials"] = [dict(p, amp=p["amp"] * g, fast_amp=p["fast_amp"] * g) for p in at[k, up, a]["partials"]]
                break


def main():
    for p in sorted((ROOT / "instruments").glob("*/*/*/*.yinse.json")):
        rel = p.parent.relative_to(ROOT / "instruments").as_posix()
        if not stringless(rel):
            continue
        old = p.read_text(); t = json.loads(old)
        if t.get("format") != "muser-yinse-modal":
            continue
        before = (json.dumps(t), sum(not n["partials"] for n in t["notes"])); clean(t, rel not in TINES)
        assert sum(not n["partials"] for n in t["notes"]) <= before[1], f"{rel}: a note lost all its tone"
        if json.dumps(t) == before[0]:
            continue
        p.write_text(json.dumps(t, ensure_ascii=False, separators=(",", ":")))
        m = p.parent / "meta.json"; d = json.loads(m.read_text()); x = d.setdefault("extracted", {})
        if "taken out" not in x.get("notes", ""):
            x["notes"] = (x.get("notes", "") + NOTE).strip()
            m.write_text(json.dumps(d, ensure_ascii=False, indent=2))
        print(rel)


if __name__ == "__main__":
    main()
