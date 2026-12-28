"""Layout spec model: the one shape every measurement is written into.

A spec is a flat list of nodes in paint order. Geometry is in logical pixels,
so a 3x screenshot and a 1x render describe the same screen.

Node keys (short on purpose - they are paid for in tokens):
  i id, p parent id, k kind, r [x,y,w,h], t text,
  f font family, s size, w weight, lh line height, ls letter spacing, c text colour,
  fill background, st stroke colour, sw stroke width, rad corner radius, sh shadow,
  op opacity, z paint order, pad [l,t,r,b], gap, al text align, fl flags,
  ov overflow, conf confidence 0..1, m measured-by (tree|dom|pixels).
"""

import hashlib
import json
import re

SPEC_VERSION = 1

KINDS = (
    "screen", "box", "text", "image", "icon", "input", "button", "divider",
    "scroll", "row", "col", "stack", "spacer", "chart", "canvas", "unknown",
)

# Words an agent may write for a kind, mapped onto the closed set above.
KIND_ALIASES = {
    "container": "box", "card": "box", "surface": "box", "panel": "box",
    "label": "text", "paragraph": "text", "heading": "text",
    "img": "image", "picture": "image", "avatar": "image", "logo": "image",
    "field": "input", "textfield": "input", "text_field": "input", "search": "input",
    "btn": "button", "link": "button", "chip": "button",
    "hr": "divider", "rule": "divider", "separator": "divider",
    "list": "scroll", "listview": "scroll", "grid": "scroll",
    "hrow": "row", "column": "col", "vcol": "col",
    "sizedbox": "spacer", "empty": "spacer",
}

REQUIRED = ("i", "k", "r")

_NAMED = {"white": "#FFFFFF", "black": "#000000", "transparent": "#00000000"}


def norm_colour(value):
    """Return #RRGGBB or #RRGGBBAA, or None when the value is not a colour."""
    if value is None:
        return None
    text = str(value).strip().lower()
    text = _NAMED.get(text, text)
    if text.startswith("#"):
        body = text[1:]
        if len(body) == 3:
            body = "".join(ch * 2 for ch in body)
        if len(body) in (6, 8) and re.fullmatch(r"[0-9a-f]+", body):
            return "#" + body.upper()
        return None
    match = re.fullmatch(r"rgba?\(([^)]+)\)", text)
    if match:
        parts = [p.strip() for p in match.group(1).replace("/", " ").split(",")]
        nums = []
        for part in parts:
            if part.endswith("%"):
                nums.append(round(float(part[:-1]) * 2.55))
            elif "." in part:
                nums.append(round(float(part) * 255))
            else:
                nums.append(int(float(part)))
        if len(nums) >= 3:
            out = "#%02X%02X%02X" % tuple(max(0, min(255, n)) for n in nums[:3])
            if len(nums) == 4:
                out += "%02X" % max(0, min(255, nums[3]))
            return out
    return None


def norm_kind(value):
    kind = str(value or "unknown").strip().lower().replace(" ", "_")
    kind = KIND_ALIASES.get(kind, kind)
    return kind if kind in KINDS else "unknown"


def normalise(spec):
    """Coerce loose input into a valid spec; raise ValueError when hopeless."""
    if not isinstance(spec, dict):
        raise ValueError("spec must be a JSON object")
    nodes = spec.get("n") or spec.get("nodes") or []
    if not isinstance(nodes, list) or not nodes:
        raise ValueError("spec has no nodes")
    out_nodes = []
    seen = set()
    for raw in nodes:
        node = dict(raw)
        if "id" in node and "i" not in node:
            node["i"] = node.pop("id")
        if "rect" in node and "r" not in node:
            node["r"] = node.pop("rect")
        node["k"] = norm_kind(node.get("k"))
        node["i"] = int(node.get("i", len(out_nodes)))
        if node["i"] in seen:
            raise ValueError("duplicate node id %s" % node["i"])
        seen.add(node["i"])
        rect = node.get("r")
        if not isinstance(rect, (list, tuple)) or len(rect) != 4:
            raise ValueError("node %s has no [x,y,w,h]" % node["i"])
        node["r"] = [round(float(v), 2) for v in rect]
        for key in ("fill", "st", "c"):
            if key in node:
                colour = norm_colour(node[key])
                if colour:
                    node[key] = colour
                else:
                    node.pop(key)
        if "p" in node and node["p"] is not None:
            node["p"] = int(node["p"])
        out_nodes.append(node)
    out = {k: v for k, v in spec.items() if k not in ("nodes", "n")}
    out["v"] = int(out.get("v") or SPEC_VERSION)
    out["n"] = out_nodes
    viewport = out.get("vp") or {}
    out["vp"] = {
        "w": round(float(viewport.get("w") or 0), 2),
        "h": round(float(viewport.get("h") or 0), 2),
        "dpr": float(viewport.get("dpr") or 1),
    }
    out.setdefault("src", "unknown")
    return out


def validate(spec):
    """Return a list of human-readable problems; empty means valid."""
    problems = []
    if spec.get("v") != SPEC_VERSION:
        problems.append("spec version %r, expected %d" % (spec.get("v"), SPEC_VERSION))
    nodes = spec.get("n") or []
    if not nodes:
        problems.append("no nodes")
    ids = {node["i"] for node in nodes}
    roots = 0
    for node in nodes:
        missing = [key for key in REQUIRED if key not in node]
        if missing:
            problems.append("node %s missing %s" % (node.get("i"), ",".join(missing)))
        if node.get("k") not in KINDS:
            problems.append("node %s has unknown kind %r" % (node.get("i"), node.get("k")))
        parent = node.get("p")
        if parent is None:
            roots += 1
        elif parent not in ids:
            problems.append("node %s points at missing parent %s" % (node["i"], parent))
        if node.get("r") and (node["r"][2] < 0 or node["r"][3] < 0):
            problems.append("node %s has negative size" % node["i"])
    if roots != 1:
        problems.append("%d root nodes, expected exactly 1" % roots)
    if not spec.get("vp", {}).get("w"):
        problems.append("viewport width missing")
    return problems


def canonical(spec):
    return json.dumps(spec, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(spec):
    return hashlib.sha256(canonical(spec).encode("utf-8")).hexdigest()[:16]


def load(path):
    with open(path, "r", encoding="utf-8") as handle:
        return normalise(json.load(handle))


def dumps(spec, indent=None):
    if indent:
        return json.dumps(spec, ensure_ascii=False, indent=indent)
    return json.dumps(spec, ensure_ascii=False, separators=(",", ":"))


def dump(spec, path, indent=None):
    text = dumps(spec, indent=indent)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    return text


def tokens(text):
    """Rough token count: characters / 4, rounded up. Stated everywhere it is used."""
    return (len(text) + 3) // 4


def by_id(spec):
    return {node["i"]: node for node in spec["n"]}


def label(spec, node):
    """Stable human path such as 'col / row / text "Total"' used in diff findings."""
    index = by_id(spec)
    parts = []
    current = node
    guard = 0
    while current is not None and guard < 64:
        piece = current["k"]
        if current.get("t"):
            piece += ' "%s"' % (current["t"][:24],)
        parts.append(piece)
        parent = current.get("p")
        current = index.get(parent) if parent is not None else None
        guard += 1
    return " / ".join(reversed(parts))


def area(node):
    rect = node["r"]
    return max(0.0, rect[2]) * max(0.0, rect[3])
