"""Reads Forestry 1.7.10's bee definitions out of `javap -c -p -constants` dumps into JSON.

usage: extract.py <javap dir> <out.json>

A tiny symbolic stack machine over the simple bytecode of BeeDefinition$N, BeeBranchDefinition$N
and the item enums: it records the calls that set species properties, alleles and mutations.
"""
import json
import re
import sys
from pathlib import Path

D = Path(sys.argv[1])


def methods(text):
    """name -> list of instruction lines, for each method in a javap dump."""
    out, name, body = {}, None, []
    for line in text.splitlines():
        m = re.match(r"^  (?:[\w$<>\[\].,]+ )*?([\w$<>]+)\((.*)\);$", line) or re.match(r"^  static \{\};$", line)
        if m:
            if name:
                out.setdefault(name, body)
            name = m.group(1) if m.lastindex else "<clinit>"
            body = []
            continue
        ins = re.match(r"^\s+\d+: (\w+)\s*(.*)$", line)
        if ins and name:
            body.append((ins.group(1), ins.group(2)))
    if name:
        out.setdefault(name, body)
    return out


def nargs(desc):
    """Argument count and whether it returns a value, from a method descriptor."""
    args, ret = re.match(r"\((.*)\)(.*)", desc).groups()
    n = len(re.findall(r"\[*(?:L[^;]+;|[ZBCSIJFD])", args))
    return n, ret != "V"


def short(field):
    # forestry/core/genetics/alleles/EnumAllele$Speed.SLOWEST -> Speed.SLOWEST
    f = field.split(":")[0]
    owner, _, name = f.rpartition(".")
    owner = owner.split("/")[-1].split("$")[-1]
    return f"{owner}.{name}" if owner else name


class Call:
    def __init__(self, name, recv, args):
        self.name, self.recv, self.args = name, recv, args

    def __repr__(self):
        return f"{self.name}({self.recv!r}, {self.args!r})"


def run(body, record):
    """Runs straight-line code; each recorded call is passed to `record`."""
    stack = []
    for op, rest in body:
        comment = rest.split("// ", 1)[1] if "// " in rest else ""
        if op in ("getstatic", "getfield"):
            if op == "getfield" and stack:
                stack.pop()
            stack.append(short(comment.split(" ", 1)[1]))
        elif op in ("ldc", "ldc_w", "ldc2_w"):
            kind, _, val = comment.partition(" ")
            if kind == "String":
                stack.append(val)
            elif kind in ("int", "long"):
                stack.append(int(val.rstrip("l")))
            elif kind in ("float", "double"):
                stack.append(float(val.rstrip("fd")))
            else:
                stack.append(comment)
        elif op.startswith("iconst_"):
            stack.append(-1 if op.endswith("m1") else int(op[-1]))
        elif op.startswith("fconst_"):
            stack.append(float(op[-1]))
        elif op in ("bipush", "sipush"):
            stack.append(int(rest.split()[0]))
        elif op.startswith("aload") or op.startswith("iload"):
            stack.append("this" if op in ("aload_0",) else f"local{rest or op[-1]}")
        elif op == "aconst_null":
            stack.append(None)
        elif op == "new":
            stack.append(["new", comment.split("class ")[-1]])
        elif op == "dup":
            stack.append(stack[-1])
        elif op == "pop":
            if stack:
                stack.pop()
        elif op.startswith("invoke"):
            m = re.search(r"Method ([^:]+):(\S+)", comment)
            name, desc = m.group(1), m.group(2)
            n, returns = nargs(desc)
            args = [stack.pop() if stack else None for _ in range(n)][::-1] if n else []
            recv = None if op == "invokestatic" else (stack.pop() if stack else None)
            mname = name.split(".")[-1].strip('"')
            if mname == "<init>":
                # new X; dup; args; <init>: the dup'd copy is consumed, leave a value.
                if stack and stack[-1] is recv:
                    stack.pop()
                cls = recv[1] if isinstance(recv, list) else "?"
                val = {"new": cls.split("/")[-1], "args": args}
                if cls.endswith("Color"):
                    val = args[0]
                stack.append(val)
                record(Call("new", cls, args))
                continue
            c = Call(mname, recv, args)
            record(c)
            if returns:
                if mname == "valueOf" and args:
                    stack.append(args[0])
                elif mname == "get" and len(args) == 2:
                    stack.append({"item": short(name.replace("/", ".")) if False else name.split("/")[-1].split(".")[0], "kind": args[0], "count": args[1]})
                else:
                    stack.append({"call": mname, "args": args, "recv": recv})
        elif op in ("putstatic", "putfield"):
            v = stack.pop() if stack else None
            if op == "putfield" and stack:
                stack.pop()
            record(Call("put", short(comment.split(" ", 1)[1]), [v]))
        elif op in ("return", "areturn", "checkcast", "nop"):
            pass
        elif op in ("anewarray", "newarray"):
            if stack:
                stack.pop()
            stack.append([])
        elif op == "aastore":
            v = stack.pop(); stack.pop(); arr = stack.pop()
            if isinstance(arr, list):
                arr.append(v)
        else:
            # Branches and the like: stop interpreting this method.
            return False
    return True


def text(name):
    return (D / f"{name}.txt").read_text(errors="replace")


def stackdesc(v):
    if isinstance(v, dict) and "item" in v:
        return {"item": v["item"], "kind": v["kind"].split(".")[-1] if isinstance(v["kind"], str) else v["kind"], "count": v["count"]}
    if isinstance(v, dict) and v.get("new") == "ItemStack":
        a = v["args"]
        it = a[0]
        if isinstance(it, dict) and "call" in it:
            it = it["call"] + ":" + ",".join(map(str, it["args"]))
        return {"stack": it, "count": a[1] if len(a) > 1 else 1, "meta": a[2] if len(a) > 2 else 0}
    if isinstance(v, dict) and "call" in v:
        return {"call": v["call"], "args": [str(x) for x in v["args"]], "recv": str(v["recv"])}
    return v


# ---- Species: constructor args from BeeDefinition's clinit ----
species = []
order = []


def clinit_rec(c):
    if c.name == "new" and "BeeDefinition$" in c.recv:
        name, _, branch, binomial, dominant, primary, secondary = c.args
        species.append({"enum": name, "class": c.recv.split("/")[-1], "branch": branch.split(".")[-1],
                        "binomial": binomial, "dominant": bool(dominant), "primary": primary, "secondary": secondary})


run(methods(text("forestry.apiculture.genetics.BeeDefinition"))["<clinit>"], clinit_rec)


def species_props(cls):
    m = methods(text(f"forestry.apiculture.genetics.{cls}"))
    props = {"products": [], "specialties": [], "alleles": {}, "mutations": []}

    def rec(c):
        if c.name == "addProduct":
            props["products"].append([stackdesc(c.args[0]), c.args[1]])
        elif c.name == "addSpecialty":
            props["specialties"].append([stackdesc(c.args[0]), c.args[1]])
        elif c.name in ("setTemperature", "setHumidity", "setHasEffect", "setIsSecret", "setIsNotCounted",
                        "setNocturnal"):
            props[c.name[3:].lower()] = c.args[0] if c.args else True
        elif c.name == "setJubilanceProvider":
            props["jubilance"] = str(c.args[0])
        elif c.name == "set" and len(c.args) == 3:
            props["alleles"][str(c.args[1]).split(".")[-1]] = c.args[2] if not isinstance(c.args[2], str) else c.args[2]
        elif c.name == "registerMutation":
            props["mutations"].append({"a": c.args[0], "b": c.args[1], "chance": c.args[2], "restrict": []})
        elif c.name.startswith("restrict") or (c.name == "setIsSecret" and False):
            if props["mutations"]:
                props["mutations"][-1]["restrict"].append([c.name] + [str(a) for a in c.args])
        if c.name == "setIsSecret" and isinstance(c.recv, dict) and c.recv.get("call") in ("registerMutation", "restrictBiomeType", "restrictTemperature", "restrictHumidity", "restrictDateRange"):
            props["mutations"][-1]["secret"] = True
    for meth in ("setSpeciesProperties", "setAlleles", "registerMutations", "setBranchProperties"):
        if meth in m:
            ok = run(m[meth], rec)
            if not ok:
                props.setdefault("partial", []).append(meth)
    return props


for s in species:
    s.update(species_props(s["class"]))

# ---- Branches ----
branches = []


def bclinit(c):
    if c.name == "new" and "BeeBranchDefinition$" in c.recv:
        branches.append({"enum": c.args[0], "class": c.recv.split("/")[-1], "scientific": c.args[2] if len(c.args) > 2 else None})


bm = methods(text("forestry.apiculture.genetics.BeeBranchDefinition"))
run(bm["<clinit>"], bclinit)
for b in branches:
    b["alleles"] = species_props(b["class"])["alleles"]
default = {}


def drec(c):
    if c.name == "set" and len(c.args) == 3:
        default[str(c.args[1]).split(".")[-1]] = c.args[2]


gd = bm["getDefaultTemplate"]; run(gd[next(i for i, (o, r) in enumerate(gd) if "AlleleHelper.instance" in r):], drec)

# ---- Allele values ----
alleles = {}
for kind in ("Speed", "Lifespan", "Fertility", "Flowering", "Territory", "Tolerance", "Flowers"):
    f = D / f"forestry.core.genetics.alleles.EnumAllele${kind}.txt"
    if not f.exists():
        continue
    vals = {}

    def arec(c, vals=vals):
        if c.name == "new" and c.recv.endswith(f"EnumAllele${kind}"):
            vals[c.args[0]] = c.args[2:]
    run(methods(f.read_text())["<clinit>"], arec)
    alleles[kind] = vals

# ---- Item enums (colours) ----
items = {}
for e in ("EnumHoneyComb", "EnumPollenCluster", "EnumPropolis", "EnumHoneyDrop"):
    vals = {}

    def irec(c, vals=vals, e=e):
        if c.name == "new" and c.recv.endswith(e):
            vals[c.args[0]] = c.args[2:]
    run(methods(text(f"forestry.apiculture.items.{e}"))["<clinit>"], irec)
    items[e] = vals

json.dump({"species": species, "branches": branches, "default": default, "alleles": alleles, "items": items},
          open(sys.argv[2], "w"), indent=1, default=str)
print(len(species), "species,", len(branches), "branches,", {k: len(v) for k, v in alleles.items()}, {k: len(v) for k, v in items.items()})
print("partial:", [s["enum"] for s in species if s.get("partial")])
