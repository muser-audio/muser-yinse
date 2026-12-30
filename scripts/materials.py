#!/usr/bin/env python3
"""第三批：有脾气的滤波器、会响的材料（body）、拆开的泛音（partials）做的乐器。没有采样。Apache-2.0。要比 0.10.2 新的 muser。
宏都在 0 的时候就是用户听过、留下的那个声音；宏和调制轮只往外加。
  uv run python scripts/materials.py            写出全部
  zsh -c 'source ~/.env; uv run python scripts/materials.py --calibrate <muser 程序>'     量响度、调 level_db（记在 classics.levels.json 里）
  zsh -c 'source ~/.env; uv run python scripts/materials.py --audition <文件夹> <muser 程序>'
然后  uv run python scripts/tags.py <muser 程序>；uv run python scripts/index.py"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import classics as c
from classics import O, U, M, F, ENV, HALL, ECHO, LOOSE, TIGHT, BASIC, SAW, SQ, MONO
FIRST = len(c.ALL)
def synth(*a, **k): c.synth(*a, version=4, date="2026-12-30", **k)
ROOM = lambda mix=0.18, s=1.8: [HALL(s, 0.6, 0.5, mix)]
MAC = lambda **k: [{"name": n, "value": v} for n, v in k.items()]
VIB = lambda x, rate=5.0: ({"shape": "sine", "rate": rate, "delay": 0.35, "rise": 0.5}, M("lfo1", "pitch", x))
SLOW = lambda rate: {"shape": "sine", "rate": rate, "retrigger": False}
HARM = {"harmonics": [round(1 / (1 + i * 0.35), 4) for i in range(24)]}
SOFT = {"harmonics": [1, .5, .35, .22, .16, .1, .08, .06, .05, .04, .03, .03, .02, .02, .02, .015]}
SILENT = dict(tables={"a": BASIC}, osc=[O(SAW, 0)])      # 响的是材料，振荡器不出声
NONE = TIGHT("The sound is the material, not a wavetable: the oscillator is silent.")
POLY = {"polyphony": 10}
RING = lambda a=0.001, r=1.0: ENV(a, 1.0, 1.0, r)       # 落多快归材料、泛音自己管

# ================================================================ 有脾气的滤波器
synth("diode-acid", "二极管酸贝斯", "bass", "Diode acid: a saw into a diode-ladder low-pass close to howling. The filter saturates as it sings, so the squelch is rubbery and nasal instead of clean; hard notes open it, overlapping notes slide. Acid lines, mono", [24, 60],
      LOOSE("A saw or a square."), {"squelch": "opens the filter and lets the envelope dig deeper", "square": "from the saw to the square"},
      tables={"a": BASIC}, osc=[O(SAW, 0.9, random_phase=0.0)], filter=F("diode", 260, 0.93, drive_db=8, keytrack=0.3),
      env={"amp": ENV(0.002, 0.25, 0.75, 0.05), "env2": ENV(0.001, 0.18, 0.0, 0.12, curve=3)}, macros=MAC(squelch=0.3, square=0.0),
      mod=[M("env2", "filter.cutoff", 2.6), M("velocity", "filter.cutoff", 1.8), M("squelch", "filter.cutoff", 2.4), M("square", "osc1.position", 0.333), M("wheel", "filter.cutoff", 1.5)], voice=MONO(0.07), velocity=0.5)
synth("talking-bass", "会说话的贝斯", "bass", "Talking bass: three saws through a driven ladder filter and then a mouth, whose vowel moves once a beat. It says something like 'wow-ee-ah' on every note. Bass lines that answer the singer, mono", [24, 60],
      LOOSE(), {"mouth": "another vowel to start from", "drive": "opens the filter before the mouth: more to say, rougher"},
      tables={"a": BASIC}, osc=[O(SAW, 0.6, unison=U(3, 0.08))], filter=F("ladder", 2500, 0.2, drive_db=10), filter2=F("vowel", 1000, 0.75), env={"amp": ENV(0.004, 0.3, 0.9, 0.08)},
      lfo=[{"shape": [[0, 0.75], [0.3, 0], [0.65, 0.5], [1, 0.75]], "beats": 1}], macros=MAC(mouth=0.0, drive=0.0),
      mod=[M("lfo1", "filter2.morph", 1.0), M("mouth", "filter2.morph", 0.5), M("drive", "filter.cutoff", 2.0), M("wheel", "filter2.cutoff", 0.7)], voice=MONO(0.03, False))
synth("torn-bass", "撕开的贝斯", "bass", "Torn bass: one oscillator shakes the cutoff of a screaming filter at audio speed, and a half-beat curve decides how hard - every half beat the note rips open and closes again. Heavy electronic drops, mono", [24, 55],
      LOOSE(), {"tear": "tears harder", "dark": "closes the filter"},
      tables={"a": BASIC}, osc=[O(SQ, 0.35, octave=-1), O(SAW, 0.6)], filter=F("ms20", 500, 0.7, drive_db=5, keytrack=0.4), env={"amp": ENV(0.003, 0.3, 0.9, 0.08)},
      lfo=[{"shape": [[0, 0], [0.4, 1], [1, 0]], "beats": 0.5}], macros=MAC(tear=0.0, dark=0.0),
      mod=[M("lfo1", "filter.fm", 9), M("lfo1", "filter.cutoff", 1.0), M("tear", "filter.fm", 6), M("dark", "filter.cutoff", -1.5), M("wheel", "filter.fm", 4)], voice=MONO(0.03, False))
synth("filter-whistle", "滤波器的口哨", "lead", "Filter whistle: there is hardly an oscillator here - a ladder filter turned up until it sings by itself, played from the keys. Pure, a little unsteady, sliding between notes. A lonely lead, mono", [48, 84],
      LOOSE("Barely heard."), {"breath": "lets the saw underneath through"},
      tables={"a": BASIC}, osc=[O(SAW, 0.05)], filter=F("ladder", 523.26, 1.0, keytrack=1.0), env={"amp": ENV(0.03, 0.3, 0.9, 0.3)}, lfo=[{"shape": "sine", "rate": 5.3, "delay": 0.4, "rise": 0.5}], macros=MAC(breath=0.0),
      mod=[M("lfo1", "filter.cutoff", 0.03), M("breath", "osc1.level", 0.3)], effects=[ECHO(0.75, 0.35, 0.25)], voice=MONO(0.09))
synth("breathing-saws", "一开一合", "pad", "Breathing saws: five saws split between two howling filters side by side, a low-pass and a high-pass, moving against each other - the sound parts in the middle and closes again every six seconds. Wide pads that never stand still", [36, 84],
      LOOSE(), {"open": "both filters further apart", "howl": "more resonance"},
      tables={"a": BASIC}, osc=[O(SAW, 0.5, unison=U(5, 0.15))], filter=F("ladder", 700, 0.8), filter2={**F("ms20hp", 2500, 0.75), "parallel": True}, env={"amp": ENV(0.4, 1, 0.9, 1.2)}, lfo=[SLOW(0.17)], macros=MAC(open=0.0, howl=0.0),
      mod=[M("lfo1", "filter.cutoff", 1.6), M("lfo1", "filter2.cutoff", -1.6), M("open", "filter.cutoff", -1.0), M("open", "filter2.cutoff", 1.0), M("howl", "filter.resonance", 0.15), M("howl", "filter2.resonance", 0.15)], voice={"polyphony": 8})

# ================================================================ 会响的材料
synth("plucked-wire", "拨一根钢丝", "pluck", "Plucked wire: a steel string picked near its end, over a wooden box. No recording and no wavetable: the string is worked out while it rings, so every key and every strength is its own. Between a harp and a guitar", [33, 84],
      NONE, {"edge": "a harder pick, closer to the end", "short": "damps the string"},
      **SILENT, body={"shape": "string", "play": "pluck", "decay": 6, "damp": 0.42, "hard": 0.45, "at": 0.14, "stiff": 0.15, "noise": 0.5, "box": 0.5, "box_size": 2}, env={"amp": RING(0.001, 0.4)}, macros=MAC(edge=0.0, short=0.0),
      mod=[M("edge", "body.hard", 0.45), M("edge", "body.at", -0.07), M("short", "body.damp", 0.45), M("velocity", "body.hard", 0.2)], voice=POLY)
synth("struck-glass", "敲玻璃杯", "bell", "Struck glass: a drinking glass hit with something hard. High and short, a little different in tone from key to key. Sparkle over a verse, music-box tunes, one note at a cut", [60, 100],
      NONE, {"soft": "hit with felt instead of a spoon", "bell": "the glass turns towards a bell"},
      **SILENT, body={"shape": "glass", "to": "bell", "morph": 0.0, "play": "strike", "decay": 2.6, "damp": 0.35, "hard": 1.0, "wide": 0.3, "noise": 0.5}, env={"amp": RING(0.001, 1.0)}, macros=MAC(soft=0.0, bell=0.0),
      mod=[M("soft", "body.hard", -0.7), M("bell", "body.morph", 1.0)], effects=ROOM(0.12), voice=POLY)
synth("iron-sheet", "一块铁皮", "fx", "Iron sheet: a big plate of iron hit hard. It has no real note: low keys are a scrapyard gong, high ones a pan. For accents, transitions and scenes, one hit at a time", [24, 72],
      NONE, {"soft": "a mallet instead of a hammer", "dull": "someone's hand on the plate"},
      **SILENT, body={"shape": "plate", "play": "strike", "decay": 5, "damp": 0.1, "hard": 1.0, "at": 0.23, "wide": 0.9, "noise": 0.5}, env={"amp": RING(0.001, 2.0)}, macros=MAC(soft=0.0, dull=0.0),
      mod=[M("soft", "body.hard", -0.7), M("dull", "body.damp", 0.5)], voice=POLY)
synth("reed-tube", "一根芦管", "lead", "Reed tube: a stopped tube with a reed on it - hollow and woody, somewhere near a clarinet, but not a copy of one. Lean on the wheel and the player bites the reed. Slow low melodies, mono", [40, 79],
      NONE, {"bite": "a harder reed, more edge", "blow": "blown harder"},
      **SILENT, body={"shape": "tube", "play": "reed", "force": 0.45, "hard": 0.4, "at": 0, "decay": 0.7, "damp": 0.55, "noise": 0.5}, filter=F("lp12", 3500, 0.1, keytrack=0.4), env={"amp": RING(0.02, 0.12)}, lfo=[VIB(0.08)[0]], macros=MAC(bite=0.0, blow=0.0),
      mod=[VIB(0.08)[1], M("bite", "body.hard", 0.4), M("wheel", "body.hard", 0.3), M("bite", "filter.cutoff", 0.8), M("blow", "body.force", 0.3)], effects=ROOM(), voice=MONO(0.0))
synth("string-into-bell", "弦变成钟", "bell", "String into bell: plucked, it is a string; while it rings it slowly turns into a bell. The change takes a second and a half, so long notes tell the whole story and short ones stay a harp. Openings, endings, a melody with room around it", [40, 88],
      NONE, {"bell": "a bell from the start", "hard": "a harder pick"},
      **SILENT, body={"shape": "string", "to": "bell", "play": "pluck", "decay": 9, "damp": 0.25, "hard": 0.6, "at": 0.17, "wide": 0.5}, env={"amp": RING(0.001, 2.0), "env2": ENV(1.6, 1, 1, 1, curve=0)}, macros=MAC(bell=0.0, hard=0.0),
      mod=[M("env2", "body.morph", 1.0), M("bell", "body.morph", 1.0), M("hard", "body.hard", 0.4)], effects=ROOM(), voice=POLY)
synth("bowed-glass", "拉玻璃杯", "pad", "Bowed glass: a violin bow on the rim of a glass. Pure, cold and slow to speak, with a slight tremble; chords hang in the air like frost. Night scenes, quiet intros", [48, 88],
      NONE, {"press": "the bow presses harder: the tone gets an edge", "bell": "the glass turns towards a bell"},
      **SILENT, body={"shape": "glass", "to": "bell", "morph": 0.0, "play": "bow", "force": 0.5, "hard": 0.25, "at": 0.1, "decay": 2, "damp": 0.3, "wide": 0.5}, env={"amp": RING(0.3, 1.2)}, lfo=[VIB(0.08, 4.5)[0]], macros=MAC(press=0.0, bell=0.0),
      mod=[VIB(0.08, 4.5)[1], M("press", "body.hard", 0.5), M("bell", "body.morph", 0.5), M("wheel", "body.hard", 0.3)], effects=ROOM(0.3), voice=POLY)
synth("iron-reed", "铁块上的簧片", "lead", "Iron reed: a reed fixed to a plate of iron, which nobody could build. It blows like a horn and rings like scrap metal. A growling lead for low registers, mono with a short slide", [33, 72],
      NONE, {"bite": "a harder reed", "dull": "the iron rings less"},
      **SILENT, body={"shape": "plate", "play": "reed", "force": 0.6, "hard": 0.6, "at": 0.3, "decay": 0.9, "damp": 0.45, "wide": 0.6}, env={"amp": RING(0.03, 0.3)}, lfo=[VIB(0.1)[0]], macros=MAC(bite=0.0, dull=0.0),
      mod=[VIB(0.1)[1], M("bite", "body.hard", 0.35), M("wheel", "body.hard", 0.3), M("dull", "body.damp", 0.4)], effects=ROOM(), voice=MONO(0.05))
synth("saws-in-a-plate", "锯齿波灌进铁板", "pad", "Saws in a plate: five saws are not heard themselves; they are poured into something that keeps changing between an iron plate and a string, and that is what rings. A pad with a room made of metal inside it", [36, 84],
      LOOSE("Whatever you pour in shakes the plate: rich tables shake more of it."), {"dull": "the plate rings less", "metal": "stays closer to iron"},
      tables={"a": BASIC}, osc=[O(SAW, 0.35, unison=U(5, 0.12))], body={"shape": "plate", "to": "string", "morph": 0.5, "play": "none", "input": 1, "dry": 0.15, "decay": 2.5, "damp": 0.3, "at": 0.3, "wide": 1}, env={"amp": RING(0.05, 1.5)}, lfo=[SLOW(0.13)], macros=MAC(dull=0.0, metal=0.0),
      mod=[M("lfo1", "body.morph", 0.5), M("dull", "body.damp", 0.4), M("metal", "body.morph", -0.4)], voice={"polyphony": 8})
synth("growling-bow", "越拉越狠", "bass", "Growling bow: a heavy string on its way to being an iron bar, and a bow that presses harder and harder over two beats until it chokes, then starts again. Hold a note and it works by itself. Dark, physical bass lines, mono", [28, 60],
      NONE, {"press": "presses harder from the start", "open": "opens the filter"},
      **SILENT, body={"shape": "string", "to": "bar", "play": "bow", "force": 0.4, "hard": 0.0, "at": 0.2, "decay": 1, "damp": 0.45}, env={"amp": RING(0.02, 0.3)}, lfo=[{"shape": "saw_up", "beats": 2}], macros=MAC(press=0.0, open=0.0),
      mod=[M("lfo1", "body.hard", 0.8), M("lfo1", "body.at", -0.12), M("lfo1", "body.morph", 0.12), M("press", "body.hard", 0.3), M("open", "filter.cutoff", 1.5), M("wheel", "body.hard", 0.3)], filter=F("ladder", 3500, 0.2, drive_db=4), voice=MONO(0.05))

# ================================================================ 拆开的泛音
P = lambda table, voices=10, **k: dict(osc=[{"table": "a", "level": 0.6, "partials": k}], tables={"a": table}, voice={"polyphony": voices})
HARMS = LOOSE("Any table: its harmonics are what is moved about. Plain rich ones (a saw) show it best.")
SAWS = {"frames": ["saw", "square", "sine"]}
synth("saw-becomes-bell", "锯齿变钟又变回来", "pad", "Saw becomes bell: a plain saw whose harmonics slowly drift apart until it is a bell, six seconds away, and then find their way back. For one long note or an open fifth under a scene", [33, 72],
      HARMS, {"bell": "a bell from the start", "open": "opens the filter"}, **P(SAWS, wide=0.5), filter=F("lp12", 4000, 0.1, keytrack=0.4),
      env={"amp": RING(0.02, 0.6), "env2": ENV(6, 6, 0, 1, curve=0)}, macros=MAC(bell=0.0, open=0.0), mod=[M("env2", "osc1.stretch", 0.28), M("bell", "osc1.stretch", 0.25), M("wheel", "osc1.stretch", 0.1), M("open", "filter.cutoff", 1.5)])
synth("hollow-iron", "空心的铁", "bell", "Hollow iron: every harmonic but the first is moved up by half a note's worth, which is what iron pipes sound like. Clear enough for tunes, strange enough to be noticed", [48, 88],
      HARMS, {"twist": "moves the harmonics further: from pipe to scrap"}, **P(SOFT, shift=0.5, decay=6, damp=0.35, wide=0.6),
      env={"amp": RING(0.001, 1.5)}, macros=MAC(twist=0.0), mod=[M("twist", "osc1.shift", 0.35), M("wheel", "osc1.shift", 0.2)], effects=ROOM(0.2))
synth("dust-cloud", "一团云", "pad", "Dust cloud: a saw taken apart, every harmonic somewhere else, each swelling and fading on its own and each in its own place between left and right. One or two notes are enough: it is weather, not harmony", [33, 72],
      HARMS, {"order": "the dust settles into a clean note", "open": "opens the filter"}, **P(SAWS, scatter=0.35, breathe=1, rate=0.8, wide=1, seed=3), filter=F("lp12", 3000, 0.1, keytrack=0.4),
      env={"amp": RING(1.2, 2.5)}, macros=MAC(order=0.0, open=0.0), mod=[M("order", "osc1.scatter", -0.35), M("open", "filter.cutoff", 1.5), M("wheel", "osc1.scatter", 0.4)], effects=ROOM(0.35))
synth("gathering", "从乱到齐", "pad", "Gathering: every note begins as a mess of harmonics and pulls itself together within two and a half seconds until it is in tune. Slow chords or a slow bass line; the arrival is the event", [33, 76],
      HARMS, {"chaos": "a wilder mess at the start", "open": "opens the filter"}, **P(SAWS, breathe=0.5, rate=1.2, wide=1, seed=5), filter=F("lp12", 3500, 0.1, keytrack=0.4),
      env={"amp": RING(0.3, 1.0), "env2": ENV(0, 2.6, 0, 0.3, curve=0)}, macros=MAC(chaos=0.0, open=0.0), mod=[M("env2", "osc1.scatter", 1.4), M("chaos", "osc1.scatter", 0.5), M("open", "filter.cutoff", 1.5)], effects=ROOM(0.25))
synth("chord-in-a-note", "一个音开成和弦", "pad", "Chord in a note: play one key. It starts as a saw, and over two seconds its harmonics lean towards a minor seventh until the single note is a chord - one sound, not four. Play roots, not chords", [33, 64],
      HARMS, {"chord": "the chord is there from the start", "open": "opens the filter"}, **P(SAWS, notes=[0, 3, 7, 10], wide=0.7, breathe=0.35, rate=0.6), filter=F("lp12", 4500, 0.1, keytrack=0.4),
      env={"amp": RING(0.02, 0.8), "env2": ENV(2.2, 1, 1, 0.5, curve=0)}, macros=MAC(chord=0.0, open=0.0), mod=[M("env2", "osc1.pull", 1.0), M("chord", "osc1.pull", 1.0), M("open", "filter.cutoff", 1.0)], effects=ROOM(0.2))
synth("one-finger-chords", "一根手指弹和弦", "pluck", "One-finger chords: every key plucks a whole minor seventh chord, melted into one instrument. Play the root line, or an arpeggio, and the harmony comes along by itself", [33, 76],
      HARMS, {"loose": "lets the chord go: back towards a plain pluck"}, **P(HARM, notes=[0, 3, 7, 10], pull=1, decay=3.5, damp=0.3, wide=0.7),
      env={"amp": RING(0.001, 0.6)}, macros=MAC(loose=0.0), mod=[M("loose", "osc1.pull", -1.0)], effects=ROOM(0.22))
synth("rising-harmonics", "泛音一个个来", "keys", "Rising harmonics: the note arrives in pieces - first the lowest, then one harmonic after another over two seconds, like lights going on up a tower. Held notes; each key is a small arpeggio of its own", [33, 72],
      HARMS, {"iron": "the ladder is bent: towards metal"}, **P(HARM, roll=1.8, breathe=0.3, rate=0.7, wide=0.9),
      env={"amp": RING(0.005, 1.0)}, macros=MAC(iron=0.0), mod=[M("iron", "osc1.shift", 0.5), M("wheel", "osc1.stretch", 0.1)], effects=ROOM(0.25))
synth("glass-chimes", "玻璃风铃", "bell", "Glass chimes: small pieces of glass in the wind. The harmonics are spread and scattered, and no two strikes are bent quite the same. High sparse notes, wide", [57, 96],
      HARMS, {"wild": "scatters them more", "warm": "pulls them back towards a clean bell"}, **P(HARM, stretch=0.16, scatter=0.12, decay=4, damp=0.28, wide=0.9, seed=7),
      env={"amp": RING(0.001, 1.5)}, macros=MAC(wild=0.0, warm=0.0), mod=[M("random", "osc1.stretch", 0.05), M("wild", "osc1.scatter", 0.4), M("warm", "osc1.stretch", -0.13), M("warm", "osc1.scatter", -0.12)], effects=ROOM(0.28))
synth("breathing-bass", "会喘的贝斯", "bass", "Breathing bass: every harmonic of a low saw flutters by itself while all of them are slowly squeezed together and let go again. Warm, uneasy, alive on a held note", [28, 60],
      HARMS, {"open": "opens the filter", "squeeze": "crowds the harmonics: darker, rougher"}, **P(SAWS, 4, breathe=0.7, rate=5, wide=0.4), filter=F("ladder", 1400, 0.25, drive_db=5),
      env={"amp": RING(0.005, 0.15)}, lfo=[{"shape": "sine", "beats": 2}], macros=MAC(open=0.0, squeeze=0.0), mod=[M("lfo1", "osc1.stretch", -0.12), M("squeeze", "osc1.stretch", -0.15), M("open", "filter.cutoff", 1.5)])
MINE = c.ALL[FIRST:]

# 每一类一句，各按它的音域移八度
LINES = {"bass": [(0, 0, .9), (0, 1, .4), (12, 1.5, .4), (3, 2, .9), (5, 3, .9), (0, 4, 3.5)], "lead": [(0, 0, 1.4), (3, 1.5, .45), (7, 2, 1.9), (5, 4, .9), (3, 5, .9), (0, 6, 2.5)],
         "pad": [(d, s, 3.9) for s, ch in ((0, (0, 7, 12, 15)), (4, (-4, 3, 8, 12))) for d in ch], "pluck": [(d, i * .5, .9) for i, d in enumerate((0, 7, 12, 15, 19, 15, 12, 7, -4, 3, 8, 12, 15, 12, 8, 3))],
         "bell": [(0, 0, 1.4), (7, 1, 1.4), (3, 2, 1.4), (12, 3, 1.4), (10, 4, 1.4), (0, 6, 3)]}
LINES["keys"] = LINES["fx"] = [(0, 0, 3.8), (-4, 4, 3.8)]
ONE = {"saw-becomes-bell": [(0, 0, 12)], "chord-in-a-note": LINES["fx"], "gathering": LINES["fx"], "dust-cloud": [(0, 0, 7.5), (7, 0, 7.5)], "one-finger-chords": LINES["bass"]}      # 一个键就够的
def render(a, out, muser):
    name, kind, (lo, hi) = a[:3]; root = 12 * round((lo + hi) / 24) - (12 if kind in ("bass", "pad", "fx") else 0) + 9; root = root - 12 if root > hi - 12 else root; notes = ONE.get(name, LINES[kind]); end = max(s + l for _, s, l in notes)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "p.muser.json")
        json.dump({"schema_version": 1, "name": name, "tempo": 90, "tracks": [{"name": name, "instrument": f"yinse:synth/{c.OWNER}/{name}", "clips": [{"start": 0, "length": end, "notes": [{"pitch": root + d_, "start": s, "length": l, "velocity": 0.8} for d_, s, l in notes]}]}]}, open(p, "w"))
        r = subprocess.run([muser, "render", p, "-o", out, "--tail", "4"], capture_output=True, text=True, env={**os.environ, "MUSER_YINSE_PATH": c.ROOT})
        if r.returncode or "could not be loaded" in r.stdout + r.stderr: raise SystemExit(f"{name}: {(r.stdout + r.stderr)[-600:]}")      # 读不进去的会悄悄换一件来弹
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return a, float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+)", err)[-1])
if __name__ == "__main__":
    print(len(MINE), "instrument(s) written:", ", ".join(a[0] for a in MINE)); muser = sys.argv[-1] if len(sys.argv) > 2 else "muser"
    if "--calibrate" in sys.argv or "--audition" in sys.argv:
        where = os.path.expanduser(sys.argv[2]) if "--audition" in sys.argv else tempfile.mkdtemp(); os.makedirs(where, exist_ok=True)
        zh = lambda a: json.load(open(f"{c.ROOT}/instruments/synth/{c.OWNER}/{a[0]}/meta.json"))["zh"]
        with ThreadPoolExecutor(5) as e: R = list(e.map(lambda a: render(a, f"{where}/{zh(a)}（{a[0]}）.wav", muser), MINE))
        for a, I, pk in R:
            print("%-18s %6.1f LUFS, peak %5.1f" % (a[0], I, pk))
            if "--calibrate" in sys.argv: c.LEVELS[a[0]] = round(max(-18.0, min(18.0, c.LEVELS.get(a[0], 0.0) + min(-19.0 - I, -3.0 - pk))), 1)
        if "--calibrate" in sys.argv: json.dump(c.LEVELS, open(c.LEVELS_FILE, "w"), indent=1, sort_keys=True)
