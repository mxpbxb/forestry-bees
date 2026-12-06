"""Hive drops, hives and recipes from Forestry 1.7.10's PluginApiculture (javap dump), as text.

usage: extract2.py <javap dir>
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
D = Path(sys.argv[1])
import importlib.util

spec = importlib.util.spec_from_file_location("ex", Path(__file__).resolve().parent / "extract_lib.py")
ex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ex)

m = ex.methods((D / "forestry.plugins.PluginApiculture.txt").read_text(errors="replace"))
WANT = re.compile(r"HiveDrop|setIgnobleShare|addDrops|registerHive|addRecipe|put$|^new$")


def show(v, depth=0):
    if depth > 6:
        return "..."
    if isinstance(v, dict):
        if "item" in v:
            return f"{v['item']}.{v['kind']}x{v['count']}"
        if v.get("new"):
            return f"new {v['new']}({', '.join(show(a, depth + 1) for a in v['args'])})"
        if "call" in v:
            r = show(v["recv"], depth + 1) if v.get("recv") not in (None, "this") else ""
            return f"{r + '.' if r else ''}{v['call']}({', '.join(show(a, depth + 1) for a in v['args'])})"
    if isinstance(v, list):
        if v and v[0] == "new":
            return f"<{v[1].split('/')[-1]}>"
        return "[" + ", ".join(show(a, depth + 1) for a in v) + "]"
    return repr(v)


for meth in ("registerBeehiveDrops", "createHives", "registerRecipes"):
    print(f"==== {meth}")

    def rec(c):
        if WANT.search(c.name) and not (c.name == "new" and "HiveDrop" not in c.recv and "HiveDescription" not in c.recv):
            print(c.name, show(c.recv), "|", ", ".join(show(a) for a in c.args))
    ex.run(m[meth], rec, tolerant=True)
