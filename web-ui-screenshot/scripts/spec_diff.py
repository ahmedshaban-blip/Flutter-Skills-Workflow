"""Compare two specs and report named property differences, not pixel counts.

A finding names the node, the property, the expected value and the measured
one, so the fix is one line: `col / row 3 / text Total  size 18, expected 16`.
"""

from spec_model import area, by_id, label

TOLERANCES = {
    "x": 1.0, "y": 1.0, "w": 1.0, "h": 1.0,
    "s": 0.5, "lh": 0.5, "ls": 0.15,
    "rad": 0.5, "sw": 0.25, "gap": 1.0, "pad": 1.0,
    "colour": 2,
}

HARD_PROPS = {"x", "y", "w", "h", "s", "lh", "colour", "rad", "pad"}

NAMES = {"x": "x", "y": "y", "w": "width", "h": "height", "s": "size",
         "lh": "line height", "ls": "letter spacing", "rad": "radius",
         "sw": "stroke", "gap": "gap", "kind": "kind", "text": "text"}


def _colour_distance(left, right):
    if not left or not right:
        return 0 if left == right else 999
    a = [int(left[1 + i:3 + i], 16) for i in (0, 2, 4)]
    b = [int(right[1 + i:3 + i], 16) for i in (0, 2, 4)]
    return max(abs(x - y) for x, y in zip(a, b))


def _overlap(left, right):
    ax, ay, aw, ah = left["r"]
    bx, by, bw, bh = right["r"]
    x = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    y = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    inter = x * y
    union = area(left) + area(right) - inter
    return inter / union if union else 0.0


def _signature(spec, node, index):
    chain = []
    current = node
    while current is not None and len(chain) < 6:
        chain.append((current["k"], (current.get("t") or "")[:40]))
        parent = current.get("p")
        current = index.get(parent) if parent is not None else None
    return tuple(reversed(chain))


def match(reference, candidate):
    """Pair nodes by parent chain and text first, then by the largest overlap."""
    ref_index, cand_index = by_id(reference), by_id(candidate)
    used = set()
    pairs = []
    for ref in reference["n"]:
        want = _signature(reference, ref, ref_index)
        for cand in candidate["n"]:
            if cand["i"] in used:
                continue
            if _signature(candidate, cand, cand_index) == want:
                pairs.append((ref, cand))
                used.add(cand["i"])
                break
    matched = {ref["i"] for ref, _ in pairs}
    for ref in reference["n"]:
        if ref["i"] in matched:
            continue
        best, best_score = None, 0.0
        for cand in candidate["n"]:
            if cand["i"] in used or cand["k"] != ref["k"]:
                continue
            score = _overlap(ref, cand)
            if score > best_score:
                best, best_score = cand, score
        if best is not None and best_score >= 0.5:
            pairs.append((ref, best))
            used.add(best["i"])
    return pairs, [n for n in candidate["n"] if n["i"] not in used]


def _finding(severity, prop, where, message, expected, actual, delta):
    return {"severity": severity, "prop": prop, "where": where, "message": message,
            "expected": expected, "actual": actual, "delta": delta}


DEFAULTS = {"ls": 0.0, "op": 1.0, "sw": 0.0}
# Only compared when both sides report it: a gap is a layout fact, and
# space-between produces one that no other screen has.
BOTH_SIDES = {"gap"}


def _numbers(prop, tol, ref, cand, where, findings):
    expected, actual = ref.get(prop), cand.get(prop)
    if prop in BOTH_SIDES and (expected is None or actual is None):
        return
    # A property absent on one side and zero on the other is the same screen.
    if prop in DEFAULTS:
        expected = DEFAULTS[prop] if expected is None else expected
        actual = DEFAULTS[prop] if actual is None else actual
    if expected is None and actual is None:
        return
    if expected is None or actual is None:
        findings.append(_finding("soft", prop, where,
                                 "%s %s, expected %s" % (prop, actual, expected),
                                 expected, actual, None))
        return
    delta = round(float(actual) - float(expected), 2)
    if abs(delta) > tol:
        severity = "hard" if prop in HARD_PROPS else "soft"
        findings.append(_finding(severity, prop, where,
                                 "%s %g, expected %g (%+g, tol %g)" % (
                                     NAMES.get(prop, prop), actual, expected, delta, tol),
                                 expected, actual, delta))


def diff(reference, candidate, tolerances=None, strict=False):
    """Return (findings, stats). strict=True promotes every finding to hard."""
    tol = dict(TOLERANCES)
    tol.update(tolerances or {})
    findings = []
    pairs, unmatched = match(reference, candidate)

    for ref, cand in pairs:
        where = label(reference, ref)
        for prop, key in (("x", 0), ("y", 1), ("w", 2), ("h", 3)):
            delta = round(cand["r"][key] - ref["r"][key], 2)
            if abs(delta) > tol[prop]:
                findings.append(_finding(
                    "hard", prop, where,
                    "%s %g, expected %g (%+g, tol %g)" % (
                        NAMES[prop], cand["r"][key], ref["r"][key], delta, tol[prop]),
                    ref["r"][key], cand["r"][key], delta))
        if ref["k"] != cand["k"]:
            findings.append(_finding("soft", "kind", where,
                                     "kind %s, expected %s" % (cand["k"], ref["k"]),
                                     ref["k"], cand["k"], None))
        for prop in ("s", "lh", "ls", "rad", "sw", "gap"):
            _numbers(prop, tol.get(prop, 1.0), ref, cand, where, findings)
        for prop in ("fill", "c", "st"):
            if ref.get(prop) or cand.get(prop):
                distance = _colour_distance(ref.get(prop), cand.get(prop))
                if distance > tol["colour"]:
                    findings.append(_finding(
                        "hard", "colour", where,
                        "%s %s, expected %s (delta %d, tol %d)" % (
                            prop, cand.get(prop), ref.get(prop), distance, tol["colour"]),
                        ref.get(prop), cand.get(prop), distance))
        if ref.get("pad") or cand.get("pad"):
            left = list(ref.get("pad") or [0, 0, 0, 0])
            right = list(cand.get("pad") or [0, 0, 0, 0])
            for index, name in enumerate(("pad-left", "pad-top", "pad-right", "pad-bottom")):
                delta = round(right[index] - left[index], 2)
                if abs(delta) > tol["pad"]:
                    findings.append(_finding(
                        "hard", "pad", where,
                        "%s %g, expected %g (%+g)" % (name, right[index], left[index], delta),
                        left[index], right[index], delta))
        if ref.get("t") and (ref.get("t") or "").strip() != (cand.get("t") or "").strip():
            findings.append(_finding(
                "soft", "text", where,
                'text "%s", expected "%s"' % ((cand.get("t") or "")[:40], (ref.get("t") or "")[:40]),
                ref.get("t"), cand.get("t"), None))

    for cand in unmatched:
        findings.append(_finding("soft", "extra", label(candidate, cand),
                                 "node %s not in the reference" % cand["k"],
                                 None, cand["k"], None))
    matched = {ref["i"] for ref, _ in pairs}
    for ref in reference["n"]:
        if ref["i"] not in matched:
            findings.append(_finding("soft", "missing", label(reference, ref),
                                     "node %s missing from the render" % ref["k"],
                                     ref["k"], None, None))

    if strict:
        for finding in findings:
            finding["severity"] = "hard"
    order = {"hard": 0, "soft": 1}
    findings.sort(key=lambda f: (order.get(f["severity"], 2), f["prop"]))
    stats = {
        "reference_nodes": len(reference["n"]),
        "candidate_nodes": len(candidate["n"]),
        "matched": len(pairs),
        "hard": sum(1 for f in findings if f["severity"] == "hard"),
        "soft": sum(1 for f in findings if f["severity"] == "soft"),
    }
    return findings, stats
