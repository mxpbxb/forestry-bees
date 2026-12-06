"""Reads Forestry 1.7.10's bee definitions out of `javap -c -p -constants` dumps into JSON.

usage: extract.py <javap dir> <out.json>

A tiny symbolic stack machine over the simple bytecode of BeeDefinition$N, BeeBranchDefinition$N
and the item enums: it records the calls that set species properties, alleles and mutations.
"""
import json
import re
import sys
from pathlib import Path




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


def run(body, record, tolerant=False):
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
            if not tolerant:
                return False
    return True


