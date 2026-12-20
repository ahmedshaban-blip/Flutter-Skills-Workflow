#!/usr/bin/env python3
"""Smoke suite for web-hillclimb/scripts/hillclimb.py - stdlib unittest only.

Run from the skill root:
    python -m unittest discover -s test -p "test_*.py" -v
"""
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import hillclimb as hc  # noqa: E402


# ---------- fixtures ----------

def write_png(path, rgb=(255, 0, 0), w=12, h=12):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    blob = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(blob)


def make_run(tmp, screen="Dashboard", criteria="hierarchy,responsive", themes="light,dark", viewports="desktop,mobile"):
    run = os.path.join(tmp, "run")
    os.makedirs(run, exist_ok=True)
    hc.dump(os.path.join(run, "config.json"), {
        "screen": screen, "url": "http://localhost:3000", "criteria": criteria.split(","),
        "rounds": 4, "themes": themes.split(","), "viewports": viewports.split(","),
        "states": [], "settled": [], "created": hc.now(),
    })
    return run


def make_web_shots(run, label, themes=("light", "dark"), viewports=("desktop", "mobile"), rgb=None):
    for i, theme in enumerate(themes):
        for j, vp in enumerate(viewports):
            color = rgb if rgb is not None else (30 * (i + 1), 40 * (j + 1), 90)
            write_png(os.path.join(run, "shots", label, theme, f"{vp}.png"), rgb=color)


def run_cli(*args):
    argv = ["hillclimb"] + [str(a) for a in args]
    saved = sys.argv
    sys.argv = argv
    buf = io.StringIO()
    code = 0
    try:
        with redirect_stdout(buf):
            hc.main()
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    finally:
        sys.argv = saved
    return code, buf.getvalue()


def score_reply(criteria="hierarchy,responsive", overall=7):
    scores = {c: overall for c in criteria.split(",")}
    scores["overall"] = overall
    return json.dumps({"verdict": "solid", "scores": scores, "findings": [], "strengths": []})


def compare_with(overall, regressions=None, criteria="hierarchy,responsive"):
    b = {c: overall for c in criteria.split(",")}
    b["overall"] = overall
    return json.dumps({"regressions": regressions or [], "better": b, "why": "clearer hierarchy"})


def skeptic_reply(confirmed=None, retracted=None, notes=""):
    return json.dumps({"confirmed": confirmed or [], "retracted": retracted or [], "notes": notes})


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="web-hc-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.run = make_run(self.tmp)

    def write(self, name, text):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def load(self, *parts):
        return json.load(open(os.path.join(self.run, *parts), encoding="utf-8"))

    def exists(self, *parts):
        return os.path.exists(os.path.join(self.run, *parts))


# ---------- M1-M3: Pairwise-first, alternating sides, bias watch, final ----------

class M1ToM3CoreLoop(Fixture):
    def baseline(self):
        make_web_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "0", "prompt.md"))
        self.assertNotIn("0b", out)
        code, out = run_cli("finish", self.run, "0", self.write("r0.txt", score_reply("hierarchy,responsive", 6)))
        self.assertEqual(code, 0, out)

    def test_alternating_sides_and_final_reuse(self):
        self.baseline()
        make_web_shots(self.run, "1", rgb=(15, 25, 35))
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("rounds", "1", "mapping.json")["A"], "new")
        code, out = run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_with("A")))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

        make_web_shots(self.run, "2", rgb=(55, 65, 75))
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("rounds", "2", "mapping.json")["B"], "new")
        code, out = run_cli("finish", self.run, "2", "--compare", self.write("c2.txt", compare_with("B")))
        self.assertEqual(code, 0, out)

        code, out = run_cli("start", self.run, "--label", "final", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "final", "prompt.md"))

    def test_position_bias_warning(self):
        hc.dump(hc.picks_path(self.run), {"1": "A", "2": "A", "3": "A"})
        self.assertIn("position bias", hc.bias_warning(self.run))


# ---------- M4 & M7: Regression gate + skeptic ----------

class M4AndM7GateAndSkeptic(Fixture):
    def _round_one(self, reply_text, fname):
        make_web_shots(self.run, "0")
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_web_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--manual", "--no-clip")
        return run_cli("finish", self.run, "1", "--compare", self.write(fname, reply_text))

    def test_single_regression_retracted_keeps(self):
        reply = compare_with("A", [{"worse_in": "A", "evidence": "A/mobile: navbar", "what": "crowded"}])
        code, out = self._round_one(reply, "c1.txt")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "1", "skeptic-prompt.md"))
        sk = skeptic_reply(retracted=[{"evidence": "A/mobile: navbar", "why": "B has identical spacing"}])
        code, out = run_cli("finish", self.run, "1", "--skeptic", self.write("sk.txt", sk))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

    def test_same_nothing_concrete_reverts_clean(self):
        self._round_one(compare_with("same"), "c_same.txt")
        code, out = run_cli("finish", self.run, "1", "--skeptic", self.write("sk2.txt", skeptic_reply()))
        self.assertEqual(code, 1)
        self.assertIn("clean same", out)


# ---------- M5: Web design lint ----------

class M5WebLint(Fixture):
    def src(self, content, name="Page.tsx"):
        d = os.path.join(self.tmp, "src")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
        return p

    def test_web_lint_catches_focus_width_alt_and_small_text(self):
        self.src(".btn:focus { outline: none; }\n.card { width: 640px; font-size: 10px; }\n", "styles.css")
        self.src("export function Hero() { return <img src='/a.png' />; }\n", "Hero.tsx")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "src"))
        self.assertEqual(code, 0, out)
        for check in ("hidden-focus", "fixed-wide-layout", "small-text", "image-alt"):
            self.assertIn(check, out)
        self.assertGreaterEqual(self.load("lint.json")["suspects"], 4)

    def test_clean_web_fixture_passes(self):
        self.src(".btn:focus-visible { outline: 2px solid currentColor; }\n.card { max-width: 640px; font-size: 16px; }\n", "styles.css")
        self.src("export function Hero() { return <img src='/a.png' alt='Dashboard' />; }\n", "Hero.tsx")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "src"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("lint.json")["suspects"], 0)
        self.assertIn("lint OK", out)

    def test_default_project_scan_covers_vanilla_and_next_layouts(self):
        project = os.path.join(self.tmp, "project")
        os.makedirs(os.path.join(project, "app"), exist_ok=True)
        os.makedirs(os.path.join(project, "pages"), exist_ok=True)
        with open(os.path.join(project, "index.html"), "w", encoding="utf-8") as fh:
            fh.write('<meta name="viewport" content="width=device-width">\\n<button class="btn">Go</button>')
        with open(os.path.join(project, "styles.css"), "w", encoding="utf-8") as fh:
            fh.write(".btn:focus { outline: none; }\\n")
        with open(os.path.join(project, "main.mjs"), "w", encoding="utf-8") as fh:
            fh.write("document.querySelector('button')\\n")
        with open(os.path.join(project, "app", "page.tsx"), "w", encoding="utf-8") as fh:
            fh.write("export default function Page() { return <Image src='/hero.png' />; }\\n")
        with open(os.path.join(project, "pages", "index.jsx"), "w", encoding="utf-8") as fh:
            fh.write("export default function Page() { return <main />; }\\n")

        old_cwd = os.getcwd()
        try:
            os.chdir(project)
            with redirect_stdout(io.StringIO()):
                hc.cmd_lint(SimpleNamespace(run_dir=self.run, path=None, strict=False))
        finally:
            os.chdir(old_cwd)

        report = self.load("lint.json")
        self.assertEqual(report["files"], 5)
        checks = {item["check"] for item in report["findings"]}
        self.assertIn("hidden-focus", checks)
        self.assertIn("image-alt", checks)  # Next.js <Image> is covered too.


# ---------- M6: Phantom guard ----------

class M6Phantom(Fixture):
    def test_identical_web_capture_refused(self):
        make_web_shots(self.run, "0")
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_web_shots(self.run, "1")
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("PHANTOM", out)


# ---------- M-reviewer: Isolated subagent dispatch ----------

class SubagentReviewerMode(Fixture):
    def test_multiple_browser_locales_are_saved_for_the_climb(self):
        fresh_run = os.path.join(self.tmp, "multilingual-run")
        os.makedirs(fresh_run, exist_ok=True)
        make_web_shots(fresh_run, "0")
        code, out = run_cli(
            "start", fresh_run, "--manual", "--no-clip", "--screen", "Home",
            "--criteria", "hierarchy,responsive", "--locales", "en-US,ar-EG",
        )
        self.assertEqual(code, 0, out)
        cfg = json.load(open(os.path.join(fresh_run, "config.json"), encoding="utf-8"))
        self.assertEqual(cfg["locales"], ["en-US", "ar-EG"])
        self.assertEqual(
            hc._base_rel_for("light/desktop-ar-EG-state-filter-modal.png"),
            "light/desktop-ar-EG.png",
        )

    def test_api_mode_persists_provider_choice(self):
        code, out = run_cli("plan", self.run, "--reviewer-mode", "api", "--api", "openai")
        self.assertEqual(code, 0, out)
        cfg = self.load("config.json")
        self.assertEqual(cfg["reviewer_mode"], "api")
        self.assertEqual(cfg["api_provider"], "openai")

    def test_subagent_dispatches_isolated_baseline_and_compare_passes(self):
        make_web_shots(self.run, "0")
        code, out = run_cli(
            "start", self.run, "--manual", "--no-clip", "--screen", "Dashboard",
            "--criteria", "hierarchy,responsive", "--reviewer-mode", "subagent",
            "--subagent-model", "flash",
        )
        self.assertEqual(code, 0, out)
        self.assertIn("SUBAGENT REVIEWER DISPATCH", out)
        self.assertIn("reviewer_mode  : subagent", out)
        self.assertIn("subagent_model : flash", out)
        self.assertIn("prompt_file", out)
        self.assertIn("images_dir", out)
        self.assertIn("save_reply_to", out)
        self.assertIn("NO source, diff, round number", out)

        code, out = run_cli("finish", self.run, "0", self.write("baseline.json", score_reply()))
        self.assertEqual(code, 0, out)
        make_web_shots(self.run, "1", rgb=(180, 30, 40))
        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertIn("SUBAGENT REVIEWER DISPATCH", out)
        self.assertIn("folder_A", out)
        self.assertIn("folder_B", out)
        self.assertIn("subagent-compare-reply.json", out)


# ---------- M-api: Model family guard ----------

class ApiGuard(unittest.TestCase):
    def test_gemini_refused_when_orchestrator_is_gemini(self):
        old = os.environ.get("HILLCLIMB_ORCHESTRATOR")
        os.environ["HILLCLIMB_ORCHESTRATOR"] = "gemini"
        try:
            with self.assertRaises(SystemExit):
                hc._call_vision_api("gemini", "p", [])
        finally:
            if old is None:
                os.environ.pop("HILLCLIMB_ORCHESTRATOR", None)
            else:
                os.environ["HILLCLIMB_ORCHESTRATOR"] = old


# ---------- M8 & M9: DOM Discovery, States, and Delta Filter ----------

SAMPLE_DOM_JSON = {
    "viewport": [1440, 900],
    "elements": [
        {"tag": "button", "role": "button", "testid": "open-filters", "id": "", "aria_label": "Filters", "text": "Filters", "bounds": [1200, 80, 1320, 120], "center": [1260, 100], "rel": [0.875, 0.1111]},
        {"tag": "button", "role": "button", "testid": "", "id": "mobile-menu-btn", "aria_label": "Menu", "text": "", "bounds": [20, 20, 64, 64], "center": [42, 42], "rel": [0.0292, 0.0467]},
        {"tag": "a", "role": "", "testid": "", "id": "", "aria_label": "", "text": "Pricing", "bounds": [400, 20, 480, 60], "center": [440, 40], "rel": [0.3056, 0.0444]},
    ],
}


class M8AndM9DiscoverStatesDelta(Fixture):
    def test_discover_and_state_add_from_dom_file(self):
        dom_path = self.write("dom.json", json.dumps(SAMPLE_DOM_JSON))
        code, out = run_cli("discover", self.run, "--dom-file", dom_path, "--limit", "2")
        self.assertEqual(code, 0, out)
        self.assertIn("showing first 2 of 3", out)
        disc = self.load("discovered.json")
        self.assertEqual(disc["count"], 3)
        self.assertEqual(disc["elements"][0]["sel_type"], "testid")
        self.assertEqual(disc["elements"][1]["sel_type"], "id")
        self.assertEqual(disc["elements"][2]["sel_type"], "text")

        code, out = run_cli("state", self.run, "add", "Filter Modal", "--pick", "1", "--reset", "escape")
        self.assertEqual(code, 0, out)
        code, out = run_cli("state", self.run, "add", "Mobile Nav", "--pick", "2", "--viewports", "mobile", "--reset", "escape")
        self.assertEqual(code, 0, out)
        cfg = self.load("config.json")
        self.assertEqual(len(cfg["states"]), 2)
        self.assertEqual(cfg["states"][1]["viewports"], ["mobile"])

        code, _ = run_cli("state", self.run, "add", "Delete action", "--text", "Delete", "--reset", "click_again")
        self.assertEqual(code, 2)  # A destructive-looking trigger cannot be re-fired to close it.

        code, out = run_cli(
            "state", self.run, "add", "nested-form", "--text", "Continue",
            "--pre-click", "testid:open-account", "--pre-click", "text:Edit profile",
            "--fill", "input[name=email]=>demo@example.test", "--reset", "escape",
        )
        self.assertEqual(code, 0, out)
        nested = self.load("config.json")["states"][-1]
        self.assertEqual([x["sel_type"] for x in nested["pre_clicks"]], ["testid", "text"])
        self.assertEqual(nested["fills"][0]["value"], "demo@example.test")

    def test_delta_filter_keeps_base_viewport_context_by_default(self):
        make_web_shots(self.run, "0")
        write_png(os.path.join(self.run, "shots", "0", "light", "desktop-state-modal.png"), rgb=(20, 20, 20))
        write_png(os.path.join(self.run, "shots", "0", "dark", "desktop-state-modal.png"), rgb=(25, 25, 25))
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))

        # Round 1: only light/desktop-state-modal.png changed
        make_web_shots(self.run, "1")
        write_png(os.path.join(self.run, "shots", "1", "light", "desktop-state-modal.png"), rgb=(230, 30, 30))
        write_png(os.path.join(self.run, "shots", "1", "dark", "desktop-state-modal.png"), rgb=(25, 25, 25))

        code, out = run_cli("start", self.run, "--manual", "--no-clip")
        self.assertEqual(code, 0, out)
        self.assertIn("1 changed + 1 base context", out)
        staged_a = sorted(os.listdir(os.path.join(self.run, "upload", "1", "A")))
        self.assertEqual(staged_a, ["light_desktop-state-modal.png", "light_desktop.png"])


# ---------- M10: Summary HTML report + Slider/Hold + html.escape ----------

class M10SummaryHtml(Fixture):
    def test_summary_report_renders_slider_timeline_and_escapes_html(self):
        make_web_shots(self.run, "0")
        write_png(os.path.join(self.run, "shots", "0", "light", "desktop-state-modal.png"), rgb=(10, 10, 10))
        run_cli("start", self.run, "--manual", "--no-clip")
        r0 = json.dumps({
            "verdict": "Fix <Modal> spacing",
            "scores": {"hierarchy": 5, "responsive": 6, "overall": 5},
            "findings": [], "strengths": ["Clean <header>"],
        })
        run_cli("finish", self.run, "0", self.write("r0.txt", r0))

        make_web_shots(self.run, "1", rgb=(80, 90, 100))
        write_png(os.path.join(self.run, "shots", "1", "light", "desktop-state-modal.png"), rgb=(120, 120, 120))
        run_cli("start", self.run, "--manual", "--no-clip")
        run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_with("A")))

        run_cli("start", self.run, "--label", "final", "--no-clip")
        run_cli("finish", self.run, "final", self.write("rf.txt", score_reply("hierarchy,responsive", 9)))

        code, out = run_cli("compare-html", self.run)
        self.assertEqual(code, 0, out)
        summary_path = os.path.join(self.run, "review-summary.html")
        self.assertTrue(os.path.exists(summary_path))
        html_text = open(summary_path, encoding="utf-8").read()
        self.assertIn("Full Climb Summary", html_text)
        self.assertIn("Progression Timeline", html_text)
        self.assertIn("desktop · State: modal", html_text)
        self.assertIn("cmp-range", html_text)
        self.assertIn("cmp-hold-wrap", html_text)
        self.assertIn("&lt;Modal&gt;", html_text)
        self.assertNotIn("Fix <Modal>", html_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
