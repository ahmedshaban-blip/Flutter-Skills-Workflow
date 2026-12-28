"""Render a spec as the smallest text that still reads as a screen.

The table is the form an agent reads: one line per node, values in a fixed
order so a change is visible by eye. The JSON form is what the tools consume.
"""

from spec_model import tokens


def _num(value):
    return ("%g" % value) if isinstance(value, float) else str(value)


def _rect(node):
    x, y, w, h = node["r"]
    return "%s,%s %sx%s" % (_num(x), _num(y), _num(w), _num(h))


def _style(node):
    bits = []
    if node.get("f"):
        bits.append(str(node["f"]).replace(" ", "_"))
    for key, suffix in (("s", ""), ("w", "w"), ("lh", "lh"), ("ls", "ls")):
        if node.get(key) is not None and not (key == "ls" and not node[key]):
            bits.append("%s%s" % (_num(node[key]), suffix))
    if node.get("fill"):
        bits.append("fill" + node["fill"])
    if node.get("c"):
        bits.append(node["c"])
    if node.get("st"):
        bits.append("st" + node["st"])
    if node.get("rad"):
        bits.append("r" + _num(node["rad"]))
    if node.get("op") is not None and node["op"] != 1:
        bits.append("op" + _num(node["op"]))
    if node.get("pad") and any(node["pad"]):
        bits.append("pad" + "/".join(_num(v) for v in node["pad"]))
    if node.get("gap"):
        bits.append("gap" + _num(node["gap"]))
    if node.get("al") and node["al"] != "start":
        bits.append(str(node["al"]))
    for flag in node.get("fl") or []:
        bits.append(str(flag))
    return " ".join(bits)


def _text(node):
    value = node.get("t")
    if not value:
        return ""
    return '"%s"' % str(value).replace("\n", "\\n")


def table(spec, indent="  "):
    head = "%s %s vp=%sx%s dpr %s dir %s theme %s state %s" % (
        spec.get("screen", "screen"), spec.get("src", "?"),
        _num(spec["vp"]["w"]), _num(spec["vp"]["h"]), _num(spec["vp"]["dpr"]),
        spec.get("dir", "?"), spec.get("theme", "?"), spec.get("state", "default"))
    lines = [head]
    width_k = max([len(node["k"]) for node in spec["n"]] + [2])
    for node in spec["n"]:
        lines.append("%s%3s %3s %-*s %-18s %-30s %s" % (
            indent, node["i"], "-" if node.get("p") is None else node["p"],
            width_k, node["k"], _rect(node), _style(node), _text(node)))
    return "\n".join(line.rstrip() for line in lines)


def md(spec):
    lines = ["| id | parent | kind | x | y | w | h | style | text |",
             "|---:|---:|---|---:|---:|---:|---:|---|---|"]
    for node in spec["n"]:
        x, y, w, h = node["r"]
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            node["i"], "" if node.get("p") is None else node["p"], node["k"],
            _num(x), _num(y), _num(w), _num(h), _style(node),
            _text(node).replace("|", "\\|")))
    return "\n".join(lines)


def cost(spec):
    """What this screen costs to read, in characters and estimated tokens."""
    rendered = table(spec)
    return {
        "nodes": len(spec["n"]),
        "chars": len(rendered),
        "tokens": tokens(rendered),
        "per_node": round(len(rendered) / max(1, len(spec["n"])), 1),
    }


def image_cost(width, height):
    """Estimate of what reading the screenshot itself costs instead.

    (w*h)/750 is the flat image budget the large vision models publish. It is an
    estimate, and every report that prints it says so.
    """
    pixels = float(width) * float(height)
    return {"chars": int(pixels), "tokens": int(round(pixels / 750.0))}


def findings(findings_list, limit=40):
    if not findings_list:
        return "no differences"
    lines = []
    for finding in findings_list[:limit]:
        lines.append("%-5s %-6s %-42s %s" % (
            finding["severity"], finding["prop"], finding["where"][-42:],
            finding["message"]))
    if len(findings_list) > limit:
        lines.append("... %d more" % (len(findings_list) - limit))
    return "\n".join(lines)
