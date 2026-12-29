"""Tests for the measured-spec pipeline: format, collapse, diff, cache, pixels."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))

import spec_cache
import spec_diff
import spec_elements
import spec_model
import spec_render

FIXTURES = os.path.join(HERE, "fixtures")

RAW = {
    "viewport": {"w": 390, "h": 844, "dpr": 3},
    "dir": "rtl", "theme": "dark", "loc": "ar",
    "elements": [
        {"id": 0, "parent": None, "type": "MaterialApp", "kind": "screen",
         "rect": [0, 0, 390, 844], "fill": "#0E0F12", "children": 1},
        {"id": 1, "parent": 0, "type": "Padding", "kind": "box",
         "rect": [0, 0, 390, 844], "padding": [16, 0, 16, 0], "children": 1},
        {"id": 2, "parent": 1, "type": "Column", "kind": "col",
         "rect": [16, 16, 358, 200], "children": 2},
        {"id": 3, "parent": 2, "type": "Text", "kind": "text",
         "rect": [16, 16, 358, 24], "text": "المجموع",
         "style": {"family": "Cairo", "size": 16, "weight": 600, "lineHeight": 24,
                   "colour": "#EDEDED"}, "children": 0},
        {"id": 4, "parent": 2, "type": "Text", "kind": "text",
         "rect": [16, 56, 358, 24], "text": "EGP 240",
         "style": {"family": "Cairo", "size": 16, "weight": 600, "lineHeight": 24,
                   "colour": "#EDEDED"}, "children": 0},
    ],
}


def spec_from_raw(raw=None):
    return spec_model.normalise(spec_elements.from_raw(raw or RAW))


class ModelTests(unittest.TestCase):
    def test_colour_forms(self):
        self.assertEqual(spec_model.norm_colour("rgb(14,15,18)"), "#0E0F12")
        self.assertEqual(spec_model.norm_colour("#0e0f12"), "#0E0F12")
        self.assertEqual(spec_model.norm_colour("rgba(0,0,0,0.5)"), "#00000080")
        self.assertIsNone(spec_model.norm_colour("not a colour"))

    def test_kind_aliases(self):
        self.assertEqual(spec_model.norm_kind("Container"), "box")
        self.assertEqual(spec_model.norm_kind("listview"), "scroll")
        self.assertEqual(spec_model.norm_kind("nonsense"), "unknown")

    def test_valid_spec_passes(self):
        self.assertEqual(spec_model.validate(spec_from_raw()), [])

    def test_validate_catches_broken_spec(self):
        spec = spec_from_raw()
        spec["n"][2]["p"] = 99
        self.assertTrue(any("missing parent" in p for p in spec_model.validate(spec)))
        broken = spec_from_raw()
        broken["n"] = [node for node in broken["n"] if node.get("p") is not None]
        self.assertTrue(any("root nodes" in p for p in spec_model.validate(broken)))

    def test_digest_is_stable(self):
        left, right = spec_from_raw(), spec_from_raw()
        self.assertEqual(spec_model.digest(left), spec_model.digest(right))
        right["n"][3]["s"] = 18
        self.assertNotEqual(spec_model.digest(left), spec_model.digest(right))


class CollapseTests(unittest.TestCase):
    def test_wrapper_is_dropped(self):
        spec = spec_from_raw()
        kinds = [node["k"] for node in spec["n"]]
        self.assertNotIn("box", kinds)
        self.assertEqual(len(spec["n"]), 4)

    def test_padding_is_counted_once(self):
        # The Padding wrapper reports 16; the Column it holds starts at x=16.
        # Derived from rects, so the wrapper's own padding is not added again.
        raw = json.loads(json.dumps(RAW))
        raw["elements"].append({"id": 5, "parent": 0, "type": "Container", "kind": "box",
                                "rect": [16, 400, 358, 96], "fill": "#1E2026", "children": 1})
        raw["elements"].append({"id": 6, "parent": 5, "type": "Text", "kind": "text",
                                "rect": [32, 416, 326, 24], "text": "Total", "children": 0})
        spec = spec_from_raw(raw)
        card = [node for node in spec["n"] if node.get("fill") == "#1E2026"][0]
        self.assertEqual(card["pad"], [16, 16, 16, 56])

    def test_gap_from_rects(self):
        spec = spec_from_raw()
        column = [node for node in spec["n"] if node["k"] == "col"][0]
        self.assertEqual(column["gap"], 16)

    def test_rtl_and_locale_are_carried(self):
        spec = spec_from_raw()
        self.assertEqual(spec["dir"], "rtl")
        self.assertEqual(spec["loc"], "ar")


class RenderTests(unittest.TestCase):
    def test_table_has_one_line_per_node(self):
        table = spec_render.table(spec_from_raw())
        self.assertEqual(len(table.splitlines()), 5)
        self.assertIn("المجموع", table)

    def test_cost_is_under_budget(self):
        cost = spec_render.cost(spec_from_raw())
        self.assertLess(cost["per_node"], 160)
        self.assertEqual(cost["nodes"], 4)

    def test_image_cost_matches_pixel_rule(self):
        self.assertEqual(spec_render.image_cost(1170, 2532)["tokens"], 3950)


class DiffTests(unittest.TestCase):
    def test_identical_specs_have_no_findings(self):
        findings, stats = spec_diff.diff(spec_from_raw(), spec_from_raw())
        self.assertEqual(findings, [])
        self.assertEqual(stats["hard"], 0)

    def test_changed_size_is_a_named_finding(self):
        reference = spec_from_raw()
        candidate = spec_from_raw()
        candidate["n"][2]["s"] = 18
        findings, stats = spec_diff.diff(reference, candidate)
        self.assertEqual(stats["hard"], 1)
        self.assertIn("size 18, expected 16", findings[0]["message"])
        self.assertIn("المجموع", findings[0]["where"])

    def test_within_tolerance_is_quiet(self):
        reference = spec_from_raw()
        candidate = spec_from_raw()
        candidate["n"][1]["r"] = [16.5, 16.0, 358.0, 200.0]
        findings, stats = spec_diff.diff(reference, candidate)
        self.assertEqual(stats["hard"], 0)

    def test_changed_colour_names_both(self):
        reference = spec_from_raw()
        candidate = spec_from_raw()
        candidate["n"][0]["fill"] = "#0E0F13"
        findings, stats = spec_diff.diff(reference, candidate)
        self.assertEqual(stats["hard"], 0)  # delta 1, inside the colour tolerance
        candidate["n"][0]["fill"] = "#FFFFFF"
        findings, stats = spec_diff.diff(reference, candidate)
        self.assertEqual(stats["hard"], 1)

    def test_missing_node_is_reported(self):
        reference = spec_from_raw()
        candidate = spec_from_raw()
        candidate["n"] = candidate["n"][:-1]
        findings, _ = spec_diff.diff(reference, candidate)
        self.assertTrue(any(finding["prop"] == "missing" for finding in findings))

    def test_strict_promotes_everything(self):
        reference = spec_from_raw()
        candidate = spec_from_raw()
        candidate["n"][2]["t"] = "Total"
        findings, stats = spec_diff.diff(reference, candidate, strict=True)
        self.assertGreaterEqual(stats["hard"], 1)


class ImageTests(unittest.TestCase):
    def test_known_screenshot_is_measured_exactly(self):
        try:
            import spec_image
        except ImportError:  # pragma: no cover
            self.skipTest("Pillow not installed")
        path = os.path.join(FIXTURES, "known-390x844@3x.png")
        if not os.path.exists(path):
            self.skipTest("fixture missing")
        spec = spec_image.measure(path, dpr=3, screen="known")
        screen = spec["n"][0]
        self.assertEqual(screen["fill"], "#0E0F12")
        self.assertEqual(spec["vp"], {"w": 390, "h": 844, "dpr": 3.0})
        text = [node for node in spec["n"] if node["k"] == "text"][0]
        self.assertEqual(text["r"], [16, 120, 358, 8])
        self.assertEqual(text["c"], "#EDEDED")
        self.assertTrue(any("font family" in note for note in spec["inferred"]))


class TreeFixtureTests(unittest.TestCase):
    """The known screen as the probe would dump it: 15 elements, 13 nodes."""

    def load(self):
        path = os.path.join(FIXTURES, "known-tree.json")
        if not os.path.exists(path):
            self.skipTest("tree fixture missing")
        with open(path, encoding="utf-8") as handle:
            return spec_model.normalise(spec_elements.from_raw(json.load(handle)))

    def test_wrappers_cost_nothing(self):
        spec = self.load()
        self.assertEqual(len(spec["n"]), 13)
        self.assertNotIn("Padding", [node.get("type") for node in spec["n"]])

    def test_geometry_survives_the_collapse(self):
        spec = self.load()
        card = [node for node in spec["n"] if node.get("fill") == "#1E2026"][0]
        self.assertEqual(card["r"], [16, 56, 358, 58])
        self.assertEqual(card["rad"], 12)
        # 17 from the border box, minus the 1px border, is the 16 padding.
        self.assertEqual(card["pad"], [16, 16, 16, 16])

    def test_type_is_carried(self):
        spec = self.load()
        heading = [node for node in spec["n"] if node.get("t") == "Order summary"][0]
        self.assertEqual((heading["f"], heading["s"], heading["w"], heading["lh"]),
                         ("Roboto", 20, 700, 28))


class ProbeOutputTests(unittest.TestCase):
    """The dump the Dart probe actually produced for the known screen.

    test/fixtures/probe-output.json is that dump, copied from
    probe/fixture/uispec-out/ after `flutter test --update-goldens`. These
    assertions are what the probe is expected to measure.
    """

    def load(self):
        path = os.path.join(FIXTURES, "probe-output.json")
        if not os.path.exists(path):
            self.skipTest("probe output missing")
        with open(path, encoding="utf-8") as handle:
            return spec_model.normalise(spec_elements.from_raw(json.load(handle)))

    def node(self, spec, **match):
        for node in spec["n"]:
            if all(node.get(key) == value for key, value in match.items()):
                return node
        self.fail("no node matching %r" % (match,))

    def test_one_screen_and_eleven_nodes(self):
        spec = self.load()
        self.assertEqual(spec["n"][0]["k"], "screen")
        self.assertEqual(sum(1 for n in spec["n"] if n.get("p") is None), 1)
        self.assertEqual(len(spec["n"]), 11)
        self.assertEqual(spec["vp"], {"w": 390.0, "h": 844.0, "dpr": 3.0})

    def test_card_geometry_and_paint(self):
        card = self.node(self.load(), fill="#1E2026")
        self.assertEqual(card["r"], [16, 56, 358, 58])
        self.assertEqual(card["rad"], 12)
        self.assertEqual(card["st"], "#2A2D34")
        self.assertEqual(card["sw"], 1)
        self.assertEqual(card["pad"], [16, 16, 16, 16])

    def test_type_is_resolved_not_just_declared(self):
        spec = self.load()
        heading = self.node(spec, t="Order summary")
        self.assertEqual((heading["f"], heading["s"], heading["w"], heading["lh"]),
                         ("Roboto", 20, 700, 28))
        note = self.node(spec, t="Shipping is calculated at checkout.")
        self.assertEqual((note["s"], note["lh"]), (13, 18.2))

    def test_button_and_divider(self):
        spec = self.load()
        button = self.node(spec, fill="#14B8A6")
        self.assertEqual(button["r"], [16, 187, 358, 48])
        self.assertEqual(button["rad"], 24)
        divider = self.node(spec, k="divider")
        self.assertEqual(divider["r"], [16, 174, 358, 1])


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def test_put_get_and_approve(self):
        spec = spec_from_raw()
        spec["screen"] = "checkout"
        key = spec_cache.put(spec, root=self.tmp, content="abc")
        stored = spec_cache.get(key, root=self.tmp)
        self.assertEqual(len(stored["n"]), len(spec["n"]))
        entry = spec_cache.approve(spec, root=self.tmp)
        self.assertEqual(entry["nodes"], 4)
        approved = spec_cache.approved("checkout", root=self.tmp)
        self.assertEqual(spec_model.digest(approved), spec_model.digest(spec))
        self.assertEqual(len(spec_cache.listing(root=self.tmp)), 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)
