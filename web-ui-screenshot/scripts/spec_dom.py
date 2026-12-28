"""Turn a raw DOM dump into a spec.

A DOM is honest but verbose: a component arrives as six nested divs that paint
nothing and hold one child. Collapsing those wrappers is where most of the
token saving lives: an element that paints nothing and holds one child is not
part of the screen, it is part of how the screen was built. dom.js drops the
trivial ones in the browser; this module makes the same judgement on what is
left, so a nested wrapper chain costs one node.

Raw element: {id, parent, type, kind, rect:{x,y,w,h}|[x,y,w,h], text, style:{...},
              padding:[l,t,r,b], fill, radius, children:int, interactive:bool,
              z, opacity, shadow, visible, scrollable, overflow, dir, align}
"""

from spec_model import norm_colour, norm_kind

WRAPPER_KINDS = {"box", "spacer", "unknown", "col", "row"}
VISUAL_KEYS = ("fill", "st", "rad", "sh", "op", "t")
LAYOUT_KINDS = {"row", "col", "stack", "scroll"}


def _rect(raw):
    rect = raw.get("rect") or raw.get("r") or {}
    if isinstance(rect, (list, tuple)):
        return [round(float(v), 2) for v in rect]
    return [round(float(rect.get(k, 0)), 2) for k in ("x", "y", "w", "h")]


def _is_wrapper(raw, kind):
    if raw.get("t"):
        return False
    if any(raw.get(key) for key in VISUAL_KEYS if key != "t"):
        return False
    if raw.get("interactive"):
        return False
    if kind not in WRAPPER_KINDS:
        return False
    children = int(raw.get("children", 0))
    if kind in LAYOUT_KINDS and children > 1:
        return False
    return children <= 1


def collapse(raws):
    """Drop wrappers, passing their padding down to the one child they hold."""
    by_id = {int(raw["id"]): dict(raw, kind=norm_kind(raw.get("kind") or raw.get("type")))
             for raw in raws}
    parent_of = {key: (None if raw.get("parent") is None else int(raw["parent"]))
                 for key, raw in by_id.items()}
    children = {}
    for key, parent in parent_of.items():
        children.setdefault(parent, []).append(key)
    keep = {}
    for key, raw in by_id.items():
        keep[key] = not _is_wrapper(raw, raw["kind"])
    # A wrapper's padding belongs to the nearest kept descendant; if there is
    # none, the wrapper stays so the padding is not lost.
    for key in list(by_id):
        if keep.get(key):
            continue
        descendant = _nearest_kept(key, children, keep)
        if descendant is None:
            keep[key] = True
    resolved = {}
    for key, raw in by_id.items():
        if not keep[key]:
            continue
        resolved[key] = dict(raw)
    for key, raw in by_id.items():
        if keep[key]:
            continue
        padding = raw.get("padding") or [0, 0, 0, 0]
        if not any(padding):
            continue
        target = _nearest_kept(key, children, keep)
        if target is None:
            continue
        current = resolved[target]
        merged = list(current.get("padding") or [0, 0, 0, 0])
        current["padding"] = [round(merged[i] + padding[i], 2) for i in range(4)]
    # Reparent onto the nearest kept ancestor.
    for key, raw in resolved.items():
        parent = parent_of.get(key)
        while parent is not None and not keep.get(parent):
            parent = parent_of.get(parent)
        raw["parent"] = parent
    return list(resolved.values())


def _nearest_kept(key, children, keep):
    for child in children.get(key, []):
        if keep.get(child):
            return child
        found = _nearest_kept(child, children, keep)
        if found is not None:
            return found
    return None


def to_spec(raws, viewport, screen=None, source="tree", meta=None):
    """Raw elements -> a spec: kept nodes renumbered in paint order."""
    kept = collapse(raws)
    order = {id(raw): index for index, raw in enumerate(kept)}
    old_to_new = {}
    for raw in kept:
        old_to_new[int(raw["id"])] = len(old_to_new)
    nodes = []
    for raw in kept:
        node = {"i": old_to_new[int(raw["id"])], "k": raw["kind"], "r": _rect(raw)}
        parent = raw.get("parent")
        node["p"] = None if parent is None else old_to_new.get(int(parent))
        text = raw.get("text") if raw.get("text") is not None else raw.get("t")
        if text:
            node["t"] = str(text)
        style = raw.get("style") or {}
        for src_key, dst_key in (("family", "f"), ("size", "s"), ("weight", "w"),
                                 ("lineHeight", "lh"), ("letterSpacing", "ls"),
                                 ("colour", "c"), ("color", "c")):
            value = style.get(src_key, raw.get(dst_key))
            if value is not None:
                node[dst_key] = value
        if node.get("c"):
            node["c"] = norm_colour(node["c"]) or node.pop("c")
        for src_key, dst_key in (("fill", "fill"), ("stroke", "st"), ("strokeWidth", "sw"),
                                 ("radius", "rad"), ("shadow", "sh"), ("opacity", "op"),
                                 ("z", "z"), ("align", "al"), ("overflow", "ov")):
            value = raw.get(src_key)
            if value is not None:
                node[dst_key] = value
        if node.get("fill"):
            node["fill"] = norm_colour(node["fill"]) or node.pop("fill")
        flags = []
        if raw.get("visible") is False:
            flags.append("offscreen")
        if raw.get("clipped"):
            flags.append("clipped")
        if raw.get("scrollable"):
            flags.append("scrollable")
        if raw.get("interactive"):
            flags.append("interactive")
        if flags:
            node["fl"] = flags
        node["m"] = source
        nodes.append(node)
    for node in nodes:
        if node.get("p") is None:
            node["k"] = "screen"
    for index, node in enumerate(nodes):
        node["z"] = node.get("z", index)
    # A browser reports an element's own padding once, in its computed style,
    # so it is used as given; only gaps are derived from the rects.
    for node, raw in zip(nodes, kept):
        padding = raw.get("padding")
        if padding and any(padding):
            node["pad"] = [round(float(value), 2) for value in padding]
    _derive_geometry(nodes, pads=False)
    spec = {"v": 1, "screen": screen or (meta or {}).get("screen") or "screen",
            "src": source, "vp": viewport, "n": nodes}
    spec.update(meta or {})
    return spec


def _derive_geometry(nodes, pads=True):
    """Padding and gaps from measured rects, not from the widgets that made them.

    A widget tree reports padding twice - once on Container, once on the Padding
    it builds - and summing both doubles it. The distance between a parent's
    rect and its only child's rect is the same number, counted once.
    """
    children = {}
    for node in nodes:
        children.setdefault(node.get("p"), []).append(node)
    for parent, kids in children.items():
        if parent is None or not kids:
            continue
        node = next(item for item in nodes if item["i"] == parent)
        px, py, pw, ph = node["r"]
        if pads and len(kids) == 1 and node["k"] != "screen":
            cx, cy, cw, ch = kids[0]["r"]
            if cw < 0.5 * pw and ch < 0.5 * ph:
                continue
            pad = [round(max(0.0, cx - px), 2), round(max(0.0, cy - py), 2),
                   round(max(0.0, (px + pw) - (cx + cw)), 2),
                   round(max(0.0, (py + ph) - (cy + ch)), 2)]
            if any(pad):
                node["pad"] = pad
            continue
        ordered = sorted(kids, key=lambda kid: kid["r"][0])
        gaps = [round(ordered[i + 1]["r"][0] - (ordered[i]["r"][0] + ordered[i]["r"][2]), 2)
                for i in range(len(ordered) - 1)]
        if node["k"] in ("col", "scroll"):
            ordered = sorted(kids, key=lambda kid: kid["r"][1])
            gaps = [round(ordered[i + 1]["r"][1] - (ordered[i]["r"][1] + ordered[i]["r"][3]), 2)
                    for i in range(len(ordered) - 1)]
        positive = sorted(g for g in gaps if g > 0)
        if positive:
            node["gap"] = positive[len(positive) // 2]


def from_raw(raw, viewport=None, screen=None, source="tree"):
    """Accept either the documented {viewport, elements} wrapper or a bare list."""
    if isinstance(raw, list):
        raws = raw
        meta = {}
        viewport = viewport or {"w": 0, "h": 0, "dpr": 1}
    else:
        raws = raw.get("elements") or raw.get("nodes") or []
        vp = raw.get("viewport") or viewport or {}
        viewport = {"w": vp.get("w", 0), "h": vp.get("h", 0), "dpr": vp.get("dpr", 1)}
        meta = {k: raw[k] for k in ("loc", "dir", "theme", "state", "scroll", "fonts")
                if k in raw}
    return to_spec(raws, viewport, screen=screen or (raw.get("screen") if isinstance(raw, dict) else None),
                   source=source, meta=meta)
