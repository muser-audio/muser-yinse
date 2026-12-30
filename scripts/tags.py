#!/usr/bin/env python3
"""给合成器的音色量出几个词（亮、暗、宽、一直在动……，`muser yinse check` 的 tags），写进各自的 meta.json：音色浏览器照它挑。
新加、改过的音色之后跑一遍，再跑 index.py。要比 0.10.2 新的 muser。
  uv run python scripts/tags.py [muser 程序]            只量还没有的
  uv run python scripts/tags.py --all [muser 程序]"""
import json, os, pathlib, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parent.parent
ALL, args = "--all" in sys.argv, [a for a in sys.argv[1:] if a != "--all"]
def tags(d):
    r = subprocess.run([args[0] if args else "muser", "yinse", "check", f"yinse:synth/{d.parent.name}/{d.name}", "--json"], capture_output=True, text=True, env={**os.environ, "MUSER_YINSE_PATH": str(ROOT)})
    if r.returncode or not json.loads(r.stdout).get("tags"): raise SystemExit(f"{d.name}: no tags (is this muser newer than 0.10.2?) {r.stderr[-300:]}")
    return json.loads(r.stdout)["tags"]
todo = [d for d in sorted((ROOT / "instruments/synth").glob("*/*")) if (d / "meta.json").is_file() and (ALL or "tags" not in json.loads((d / "meta.json").read_text()))]
with ThreadPoolExecutor(5) as e:
    for d, t in zip(todo, e.map(tags, todo)):
        meta = json.loads((d / "meta.json").read_text()); meta["tags"] = t
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2)); print(d.name, "·", ", ".join(t))
