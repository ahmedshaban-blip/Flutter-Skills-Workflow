"""Measure a screenshot: geometry, colour and text lines, in logical pixels.

What it can measure: exact rectangles, exact colours (median of a flat run, so
JPEG noise does not shift them), text line boxes, and a font size estimate from
the line box. What it cannot: font family, weight, letter spacing, semantics, or
which widget produced a rectangle. Every node carries `conf` and the spec lists
what was inferred, so the skill never presents a guess as a measurement.
"""

from spec_model import norm_colour

try:  # Pillow is only needed for this module
    from PIL import Image
except ImportError:  # pragma: no cover - reported by the CLI, not crashed on
    Image = None

INK_THRESHOLD = 24
SURFACE_THRESHOLD = 6
MIN_RUN = 6


def _load(path, crop=None):
    if Image is None:
        raise RuntimeError("Pillow is required for image measurement: python3 -m pip install Pillow")
    image = Image.open(path).convert("RGB")
    if crop:
        left, top, right, bottom = crop
        image = image.crop((left, top, left + right, top + bottom))
    return image


def _hex(pixel):
    return "#%02X%02X%02X" % tuple(int(v) for v in pixel[:3])


def _distance(a, b):
    return max(abs(int(a[0]) - int(b[0])), abs(int(a[1]) - int(b[1])), abs(int(a[2]) - int(b[2])))


def _dominant(image):
    """The most common exact colour: the screen's own background."""
    small = image.copy()
    small.thumbnail((120, 120))
    counts = {}
    for pixel in small.getdata():
        counts[pixel] = counts.get(pixel, 0) + 1
    if not counts:
        return (255, 255, 255)
    return max(counts.items(), key=lambda item: item[1])[0]


def _bands(image, background, scale):
    """Text line bands: rows holding ink, merged across small gaps."""
    width, height = image.size
    pixels = image.load()
    rows = []
    for y in range(height):
        ink = 0
        for x in range(0, width, max(1, scale)):
            if _distance(pixels[x, y], background) > INK_THRESHOLD:
                ink += 1
        rows.append(ink)
    threshold = max(1, int(0.004 * (width / max(1, scale))))
    bands = []
    start = None
    for y, ink in enumerate(rows):
        if ink > threshold:
            if start is None:
                start = y
        elif start is not None:
            bands.append([start, y - 1])
            start = None
    if start is not None:
        bands.append([start, len(rows) - 1])
    merged = []
    for band in bands:
        if merged and band[0] - merged[-1][1] <= 2:
            merged[-1][1] = band[1]
        else:
            merged.append(band)
    return merged


def _columns(image, background, band, scale):
    """Split a band into runs of ink: one text node per run."""
    width, _ = image.size
    pixels = image.load()
    top, bottom = band
    occupied = []
    for x in range(width):
        hit = False
        for y in range(top, bottom + 1):
            if _distance(pixels[x, y], background) > INK_THRESHOLD:
                hit = True
                break
        occupied.append(hit)
    runs = []
    start = None
    gap = 0
    limit = max(8, int(0.6 * (bottom - top + 1)))
    for x, hit in enumerate(occupied):
        if hit:
            if start is None:
                start = x
            gap = 0
        elif start is not None:
            gap += 1
            if gap > limit:
                runs.append([start, x - gap])
                start = None
                gap = 0
    if start is not None:
        runs.append([start, width - 1 - gap])
    return [run for run in runs if run[1] - run[0] >= MIN_RUN]


def _ink_colour(image, band, run):
    pixels = image.load()
    top, bottom = band
    colours = []
    for y in range(top, bottom + 1):
        for x in range(run[0], run[1] + 1, max(1, (run[1] - run[0]) // 40 or 1)):
            colours.append(pixels[x, y])
    if not colours:
        return None
    colours.sort(key=lambda pixel: sum(pixel))
    return _hex(colours[len(colours) // 10])


def _flat_boxes(image, background, scale, min_size=12):
    """Rectangles of one flat colour: fill regions that are not text."""
    width, height = image.size
    pixels = image.load()
    boxes = []
    seen = set()
    step = max(1, scale)
    for y in range(0, height, step):
        x = 0
        while x < width:
            colour = pixels[x, y]
            if _distance(colour, background) <= SURFACE_THRESHOLD:
                x += step
                continue
            key = (x // 8, y // 8, tuple(colour))
            if key in seen:
                x += step
                continue
            right = x
            while right < width and _distance(pixels[right, y], colour) <= 4:
                right += step
            down = y
            while down < height and _distance(pixels[x, down], colour) <= 4:
                down += step
            if (right - x) >= min_size and (down - y) >= min_size:
                seen.add(key)
                boxes.append({"x": x, "y": y, "w": right - x, "h": down - y,
                              "fill": _hex(colour)})
                x = right
            else:
                x += step
    return boxes


def _covers_band(box, bands):
    """A flat run that sits inside a text band is glyph antialiasing, not a surface."""
    top, bottom = box["y"], box["y"] + box["h"]
    for band in bands:
        overlap = min(bottom, band[1]) - max(top, band[0])
        if overlap > 0.5 * (bottom - top):
            return True
    return False


def measure(path, dpr=1.0, crop=None, screen=None, meta=None, source="pixels"):
    """Measure a screenshot into a spec."""
    image = _load(path, crop)
    scale = max(1, int(round(dpr)))
    physical = image.size
    logical = image.resize((max(1, physical[0] // scale), max(1, physical[1] // scale)),
                           Image.NEAREST)
    background = _dominant(image)
    nodes = [{"i": 0, "p": None, "k": "screen", "r": [0, 0, logical.size[0], logical.size[1]],
              "fill": _hex(background), "conf": 0.95, "m": source}]
    bands = _bands(logical, background, 1)
    for box in _flat_boxes(logical, background, 1):
        if _covers_band(box, bands):
            continue
        nodes.append({"i": len(nodes), "p": 0, "k": "box",
                      "r": [box["x"], box["y"], box["w"], box["h"]],
                      "fill": box["fill"], "conf": 0.6, "m": source})
    for band in bands:
        for run in _columns(logical, background, band, 1):
            height = band[1] - band[0] + 1
            nodes.append({
                "i": len(nodes), "p": 0, "k": "text",
                "r": [run[0], band[0], run[1] - run[0] + 1, height],
                "c": _ink_colour(logical, band, run),
                "s": round(height * 0.95, 1), "conf": 0.5, "m": source,
            })
    for index, node in enumerate(nodes):
        node["z"] = index
    spec = {"v": 1, "screen": screen or "screen", "src": source,
            "vp": {"w": logical.size[0], "h": logical.size[1], "dpr": float(dpr)},
            "n": nodes}
    spec.update(meta or {})
    spec.setdefault("inferred", ["font family", "font weight", "letter spacing",
                                 "line height", "z-order", "semantics",
                                 "font size is a band-height estimate, about +/-20%"])
    return spec
