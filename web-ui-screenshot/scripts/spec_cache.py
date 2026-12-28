"""Per-screen cache, approved spec, and the state matrix.

Reading a screen twice is the main token leak, so a spec is stored by the hash
of the pixels or the tree it came from: measure the same screen again and the
cached spec is reused instead of the image being read again.
"""

import json
import os
import shutil
import time

from spec_model import digest, load

ROOT = ".uispec"


def paths(root=ROOT):
    return {
        "root": root,
        "cache": os.path.join(root, "cache"),
        "approved": os.path.join(root, "approved"),
        "states": os.path.join(root, "states.json"),
    }


def ensure(root=ROOT):
    for key in ("cache", "approved"):
        os.makedirs(paths(root)[key], exist_ok=True)


def key_for(source_path=None, screen=None, variant="default", content=None):
    if content is None and source_path and os.path.exists(source_path):
        import hashlib
        with open(source_path, "rb") as handle:
            content = hashlib.sha256(handle.read()).hexdigest()
    stamp = digest({"c": content, "s": screen, "v": variant})
    return "%s.%s" % ((screen or "screen"), stamp)


def put(spec, source_path=None, variant="default", root=ROOT, content=None):
    ensure(root)
    key = key_for(source_path, spec.get("screen"), variant, content)
    target = os.path.join(paths(root)["cache"], key + ".json")
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(spec, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")
    index = _index(root)
    index[key] = {
        "key": key,
        "screen": spec.get("screen"),
        "variant": variant,
        "src": spec.get("src"),
        "nodes": len(spec["n"]),
        "stored": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "digest": digest(spec),
    }
    _write_index(root, index)
    return key


def get(key, root=ROOT):
    target = os.path.join(paths(root)["cache"], key + ".json")
    return load(target) if os.path.exists(target) else None


def _index(root):
    path = os.path.join(paths(root)["cache"], "index.json")
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_index(root, index):
    ensure(root)
    with open(os.path.join(paths(root)["cache"], "index.json"), "w", encoding="utf-8") as handle:
        json.dump(index, handle, indent=1, sort_keys=True)
        handle.write("\n")


def listing(root=ROOT):
    return sorted(_index(root).values(), key=lambda row: (row.get("screen") or "", row["variant"]))


def approve(spec, variant="default", root=ROOT, approver=None):
    """Freeze a spec as the one the build is checked against."""
    ensure(root)
    name = "%s.%s.json" % (spec.get("screen") or "screen", variant)
    target = os.path.join(paths(root)["approved"], name)
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(spec, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    lock = os.path.join(paths(root)["approved"], "approved.json")
    entry = {"screen": spec.get("screen"), "variant": variant, "file": name,
             "digest": digest(spec), "nodes": len(spec["n"]),
             "approved_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "approved_by": approver or "user"}
    existing = {}
    if os.path.exists(lock):
        with open(lock, "r", encoding="utf-8") as handle:
            existing = json.load(handle)
    existing["%s.%s" % (spec.get("screen") or "screen", variant)] = entry
    with open(lock, "w", encoding="utf-8") as handle:
        json.dump(existing, handle, indent=1, sort_keys=True)
        handle.write("\n")
    return entry


def approved(screen, variant="default", root=ROOT):
    target = os.path.join(paths(root)["approved"], "%s.%s.json" % (screen, variant))
    return load(target) if os.path.exists(target) else None


def approve_list(root=ROOT):
    lock = os.path.join(paths(root)["approved"], "approved.json")
    if not os.path.exists(lock):
        return []
    with open(lock, "r", encoding="utf-8") as handle:
        return sorted(json.load(handle).values(), key=lambda row: (row["screen"] or "", row["variant"]))


def clear(root=ROOT, what="cache"):
    target = paths(root)[what]
    if what == "cache" and os.path.isdir(target):
        shutil.rmtree(target)
        return True
    return False
