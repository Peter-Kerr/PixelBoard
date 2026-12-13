"""Minimal KiCad s-expression parse/serialize + symbol library helpers."""
import re
import copy

KICAD_SYM_DIR = r"C:/Program Files/KiCad/10.0/share/kicad/symbols"


class Q(str):
    """Quoted string token."""


_tok = re.compile(r'\s*(\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+)')


def parse(text):
    stack, cur = [], []
    for m in _tok.finditer(text):
        t = m.group(1)
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif t.startswith('"'):
            cur.append(Q(t[1:-1].replace('\\"', '"').replace("\\\\", "\\")))
        else:
            cur.append(t)
    return cur[0]


def _atom(a):
    if isinstance(a, Q):
        return '"' + a.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(a, float):
        s = f"{a:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(a)


def dump(node, indent=0):
    if not isinstance(node, list):
        return _atom(node)
    pad = "\t" * indent
    simple = all(not isinstance(c, list) for c in node)
    if simple:
        return "(" + " ".join(_atom(c) for c in node) + ")"
    out = "(" + " ".join(_atom(c) for c in node if not isinstance(c, list))
    for c in node:
        if isinstance(c, list):
            out += "\n" + pad + "\t" + dump(c, indent + 1)
    return out + "\n" + pad + ")"


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def find1(node, key):
    r = find(node, key)
    return r[0] if r else None


_lib_cache = {}


def load_lib(lib):
    if lib not in _lib_cache:
        with open(f"{KICAD_SYM_DIR}/{lib}.kicad_sym", encoding="utf-8") as f:
            _lib_cache[lib] = parse(f.read())
    return _lib_cache[lib]


def get_symbol(lib, name):
    """Return flattened symbol (extends resolved), named 'lib:name'."""
    root = load_lib(lib)
    sym = next(s for s in find(root, "symbol") if s[1] == name)
    sym = copy.deepcopy(sym)
    ext = find1(sym, "extends")
    if ext:
        parent = get_symbol(lib, ext[1])
        pname = parent[1].split(":", 1)[1]
        child_props = {p[1]: p for p in find(sym, "property")}
        flat = [parent[0], Q(name)]
        for c in parent[2:]:
            if isinstance(c, list) and c[0] == "property" and c[1] in child_props:
                flat.append(child_props.pop(c[1]))
            elif isinstance(c, list) and c[0] == "symbol":
                u = copy.deepcopy(c)
                u[1] = Q(u[1].replace(pname, name, 1))
                flat.append(u)
            else:
                flat.append(c)
        # extra child props (insert before unit symbols)
        idx = next(i for i, c in enumerate(flat) if isinstance(c, list) and c[0] == "symbol")
        for p in child_props.values():
            flat.insert(idx, p)
        sym = flat
    sym[1] = Q(f"{lib}:{name}")
    return sym


def pins(sym):
    """List of dicts: unit, number, name, x, y, angle, etype (lib coords, y up)."""
    base = sym[1].split(":", 1)[1]
    out = []
    for u in find(sym, "symbol"):
        m = re.match(re.escape(base) + r"_(\d+)_(\d+)$", u[1])
        unit = int(m.group(1)) if m else 0
        for p in find(u, "pin"):
            at = find1(p, "at")
            out.append(dict(unit=unit, number=str(find1(p, "number")[1]),
                            name=str(find1(p, "name")[1]), x=float(at[1]),
                            y=float(at[2]), angle=float(at[3]) if len(at) > 3 else 0.0,
                            etype=p[1]))
    return out


if __name__ == "__main__":
    import sys
    for spec in sys.argv[1:]:
        lib, name = spec.split(":")
        s = get_symbol(lib, name)
        print("==", spec)
        for p in pins(s):
            print("  u{unit} #{number:>3} {name:<8} ({x},{y}) a{angle} {etype}".format(**p))
