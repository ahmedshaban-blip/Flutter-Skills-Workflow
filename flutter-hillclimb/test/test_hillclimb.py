#!/usr/bin/env python3
"""Smoke suite for hillclimb.py - stdlib unittest only.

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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import hillclimb as hc  # noqa: E402


# ---------- fixtures ----------

def write_png(path, rgb=(255, 0, 0), w=8, h=8):
    """A real, Pillow-readable PNG built with zlib/struct - no Pillow needed."""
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


def make_run(tmp, screen="Checkout", criteria="clarity,layout", themes="light,dark"):
    run = os.path.join(tmp, "run")
    os.makedirs(run, exist_ok=True)
    hc.dump(os.path.join(run, "config.json"), {
        "screen": screen, "criteria": criteria.split(","), "rounds": 4,
        "themes": themes.split(","), "settled": [], "created": hc.now(),
    })
    return run


def make_shots(run, label, themes=("light", "dark"), rgb=None):
    for i, theme in enumerate(themes):
        color = rgb if rgb is not None else (30 * (i + 1), 60, 90)
        write_png(os.path.join(run, "shots", label, theme, "screen.png"), rgb=color)


def run_cli(*args):
    """Run hillclimb's CLI in-process; return (exit_code, stdout)."""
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


def score_reply(criteria="clarity,layout", overall=7):
    scores = {c: overall for c in criteria.split(",")}
    scores["overall"] = overall
    return json.dumps({
        "verdict": "fine", "scores": scores, "findings": [], "strengths": [],
    })


def compare_reply(better, regressions=None, criteria="clarity,layout"):
    b = {c: better for c in criteria.split(",")}
    b["overall"] = better
    return json.dumps({
        "better": b, "why": "because", "regressions": regressions or [],
    })


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="hc-test-")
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


# ---------- M1: single baseline, noise is constant 1 ----------

class M1Baseline(Fixture):
    def test_help_lists_no_noise_subcommand(self):
        code, out = run_cli("--help")
        self.assertEqual(code, 0)
        self.assertNotIn("noise", out)
        self.assertNotIn("0b", out)

    def test_unknown_noise_subcommand_fails(self):
        code, out = run_cli("noise", self.run)
        self.assertNotEqual(code, 0)

    def test_label_picking_skips_0b(self):
        hc.dump(os.path.join(self.run, "rounds", "0", "verdict.json"),
                {"complete": True, "kind": "score", "criteria": ["clarity"]})
        self.assertEqual(hc.pick_label(self.run), "1")

    def test_walkthrough_has_no_0b_step(self):
        make_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "0", "prompt.md"))
        self.assertNotIn("0b", out)

        reply = self.write("reply-0.txt", score_reply())
        code, out = run_cli("finish", self.run, "0", reply)
        self.assertEqual(code, 0, out)
        self.assertIn("start", out)
        self.assertNotIn("0b", out)

        make_shots(self.run, "1", rgb=(9, 9, 9))
        code, out = run_cli("start", self.run, "--golden", "--label", "1")
        self.assertEqual(code, 0, out)
        self.assertNotIn("0b", out)


# ---------- M2: alternating A/B sides + bias watch ----------

class M2BlindMapping(Fixture):
    def test_mapping_for_parity(self):
        self.assertEqual(hc.mapping_for("1"), {"A": "new", "B": "kept"})
        self.assertEqual(hc.mapping_for("2"), {"A": "kept", "B": "new"})
        self.assertEqual(hc.mapping_for("3"), {"A": "new", "B": "kept"})

    def test_compare_briefs_alternate_the_new_side(self):
        make_shots(self.run, "0")
        expected = {1: "A", 2: "B", 3: "A", 4: "B"}
        for n in range(1, 5):
            make_shots(self.run, str(n), rgb=(n * 10, 20, 30))
            code, out = run_cli("brief", self.run, str(n), "--compare", "0", "--no-clip")
            self.assertEqual(code, 0, out)
            mapping = self.load("rounds", str(n), "mapping.json")
            new_side = "A" if mapping["A"] == "new" else "B"
            self.assertEqual(new_side, expected[n], mapping)

    def test_bias_warning_after_three_same_picks(self):
        hc.dump(hc.picks_path(self.run), {"1": "A", "2": "A", "3": "A"})
        self.assertIn("position bias", hc.bias_warning(self.run))

    def test_no_bias_warning_when_picks_mix(self):
        hc.dump(hc.picks_path(self.run), {"1": "A", "2": "B", "3": "A"})
        self.assertIsNone(hc.bias_warning(self.run))

    def test_logs_prints_the_bias_warning(self):
        hc.dump(os.path.join(self.run, "rounds", "0", "verdict.json"),
                {"complete": True, "kind": "score", "criteria": ["clarity"], "scores": {"overall": 7}})
        hc.dump(hc.picks_path(self.run), {"1": "A", "2": "A", "3": "A"})
        code, out = run_cli("logs", self.run)
        self.assertEqual(code, 0, out)
        self.assertIn("position bias", out)


# ---------- M3: pairwise-first; scores only at baseline and final ----------

class M3Pairwise(Fixture):
    def baseline(self):
        make_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "0", "prompt.md"))
        self.assertFalse(self.exists("rounds", "0", "prompt-compare.md"))
        code, out = run_cli("finish", self.run, "0", self.write("r0.txt", score_reply("clarity,layout", 6)))
        self.assertEqual(code, 0, out)

    def test_baseline_is_one_score_pass(self):
        self.baseline()
        verdict = self.load("rounds", "0", "verdict.json")
        self.assertTrue(verdict["complete"])
        self.assertEqual(verdict["scores"]["overall"], 6)

    def test_round_one_writes_a_compare_prompt_not_a_score(self):
        self.baseline()
        make_shots(self.run, "1", rgb=(10, 20, 30))
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "1", "prompt-compare.md"))
        self.assertFalse(self.exists("rounds", "1", "prompt.md"))
        self.assertIn("--compare", out)

    def test_pick_new_keeps_and_no_score_artifact(self):
        self.baseline()
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        code, out = run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_reply("A")))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())
        self.assertFalse(self.exists("rounds", "1", "verdict.json"))
        self.assertEqual(hc.last_kept(self.run, exclude="1"), "0")

    def test_pick_same_defers_to_skeptic(self):
        self.baseline()
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        code, out = run_cli("finish", self.run, "1", "--compare", self.write("c1s.txt", compare_reply("same")))
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "1", "skeptic-prompt.md"))

    def test_final_reuses_last_kept_captures(self):
        self.baseline()
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_reply("A")))
        code, out = run_cli("start", self.run, "--label", "final")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "final", "prompt.md"))
        code, out = run_cli("finish", self.run, "final", self.write("rf.txt", score_reply("clarity,layout", 9)))
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "final", "verdict.json"))

    def test_two_round_climb_then_final_renders(self):
        self.baseline()
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        code, out = run_cli("finish", self.run, "1", "--compare", self.write("c1.txt", compare_reply("A")))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())
        self.assertFalse(self.exists("rounds", "1", "verdict.json"))

        make_shots(self.run, "2", rgb=(40, 50, 60))
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("rounds", "2", "mapping.json"), {"A": "kept", "B": "new"})
        code, out = run_cli("finish", self.run, "2", "--compare", self.write("c2.txt", compare_reply("B")))
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())
        self.assertEqual(hc.last_kept(self.run, exclude="2"), "1")

        run_cli("start", self.run, "--label", "final")
        run_cli("finish", self.run, "final", self.write("rf.txt", score_reply("clarity,layout", 9)))

        code, out = run_cli("logs", self.run)
        self.assertEqual(code, 0, out)
        self.assertIn("kept", out)
        code, out = run_cli("compare-html", self.run, "2", "--kept", "1")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.exists(os.path.join(self.run, "review-2.html")))


# ---------- M4: evidence-first compare + regression gate ----------

def compare_with(overall, regressions, criteria="clarity,layout"):
    b = {c: overall for c in criteria.split(",")}
    b["overall"] = overall
    return json.dumps({"better": b, "why": "because", "regressions": regressions})


class M4RegressionGate(Fixture):
    def _round_one(self, reply_text, fname):
        make_shots(self.run, "0")
        run_cli("start", self.run, "--golden")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply("clarity,layout", 6)))
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        return run_cli("finish", self.run, "1", "--compare", self.write(fname, reply_text))

    def test_clean_keep(self):
        code, out = self._round_one(compare_with("A", []), "ok.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

    def test_regressions_in_new_capture_block_despite_pick(self):
        reply = compare_with("A", [
            {"worse_in": "A", "evidence": "A: bottom bar", "what": "overlaps content"},
            {"worse_in": "A", "evidence": "A: header", "what": "clipped title"},
        ])
        code, out = self._round_one(reply, "reg.txt")
        self.assertNotEqual(code, 0)
        self.assertIn("revert", out.lower())
        self.assertIn("overlaps content", out)  # every regression printed verbatim
        self.assertFalse(self.exists("rounds", "1", "skeptic-prompt.md"))

    def test_regression_in_kept_capture_does_not_block(self):
        reply = compare_with("A", [{"worse_in": "B", "evidence": "B: header", "what": "cramped"}])
        code, out = self._round_one(reply, "regb.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())

    def test_same_defers_to_a_skeptic_pass(self):
        code, out = self._round_one(compare_with("same", []), "same.txt")
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("rounds", "1", "skeptic-prompt.md"))

    def test_missing_evidence_is_pending(self):
        reply = compare_with("A", [{"worse_in": "A", "evidence": "A: somewhere"}])
        code, out = self._round_one(reply, "bad.txt")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("regression missing evidence", out)
        verdict = self.load("rounds", "1", "compare-verdict.json")
        self.assertFalse(verdict["complete"])

    def test_compare_template_lists_regressions_first(self):
        text = open(os.path.join(ROOT, "assets", "compare.md"), encoding="utf-8").read()
        self.assertLess(text.index("regressions"), text.index('"better"'))


# ---------- M5: free design lint ----------

class M5Lint(Fixture):
    def lib(self, content, name="screen.dart"):
        d = os.path.join(self.tmp, "lib")
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, name)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
        return p

    def test_all_four_checks_fire_with_file_line(self):
        p = self.lib(
            "class S { Widget b() {\n"
            "  return Column(children: [\n"
            "    Text('x', style: TextStyle(fontSize: 18)),\n"
            "    Container(color: Color(0xFF123456)),\n"
            "    IconButton(icon: Icon(Icons.add), onPressed: () {}),\n"
            "    SizedBox(width: 32, height: 32),\n"
            "  ]);\n}\n}\n")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "lib"))
        self.assertEqual(code, 0, out)
        for check in ("raw-fontsize", "hardcoded-color", "touch-target", "text-scale"):
            self.assertIn(check, out)
        self.assertIn(f"{p}:3", out)
        self.assertGreaterEqual(self.load("lint.json")["suspects"], 3)

    def test_clean_fixture_has_no_suspects(self):
        self.lib(
            "class S { Widget b(BuildContext c) {\n"
            "  final s = MediaQuery.textScalerOf(c);\n"
            "  return Text('x', style: Theme.of(c).textTheme.bodyMedium);\n"
            "}\n}\n")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "lib"))
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load("lint.json")["suspects"], 0)
        self.assertIn("lint OK", out)

    def test_theme_file_is_whitelisted(self):
        self.lib("var x = TextStyle(fontSize: 18);\nvar c = Color(0xFF000000);\n", name="app_theme.dart")
        run_cli("lint", self.run, "--path", os.path.join(self.tmp, "lib"))
        self.assertEqual(self.load("lint.json")["suspects"], 0)

    def test_strict_exits_on_suspects(self):
        self.lib("var x = TextStyle(fontSize: 18);")
        code, out = run_cli("lint", self.run, "--path", os.path.join(self.tmp, "lib"), "--strict")
        self.assertEqual(code, 1)

    def test_start_runs_lint_and_strict_aborts_before_capture(self):
        self.lib("var x = TextStyle(fontSize: 18);")
        make_shots(self.run, "0")
        code, out = run_cli("start", self.run, "--golden", "--lint-path", os.path.join(self.tmp, "lib"))
        self.assertEqual(code, 0, out)
        self.assertTrue(self.exists("lint.json"))
        os.remove(os.path.join(self.run, "rounds", "0", "prompt.md"))
        code, out = run_cli("start", self.run, "--golden", "--lint-path", os.path.join(self.tmp, "lib"), "--strict")
        self.assertEqual(code, 1)
        self.assertFalse(self.exists("rounds", "0", "prompt.md"))


# ---------- M6: phantom-change guard ----------

class M6Phantom(Fixture):
    def _baseline(self):
        make_shots(self.run, "0")
        run_cli("start", self.run, "--golden")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))

    def test_identical_capture_is_refused_as_phantom(self):
        self._baseline()
        make_shots(self.run, "1")  # identical content plus identity to round 0
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("PHANTOM", out)
        self.assertFalse(self.exists("rounds", "1", "prompt-compare.md"))

    def test_one_changed_theme_proceeds_and_is_named(self):
        self._baseline()
        write_png(os.path.join(self.run, "shots", "1", "light", "screen.png"), rgb=(200, 10, 10))
        write_png(os.path.join(self.run, "shots", "1", "dark", "screen.png"), rgb=(60, 60, 90))
        code, out = run_cli("start", self.run, "--golden")
        self.assertEqual(code, 0, out)
        self.assertIn("light", out)
        self.assertTrue(self.exists("rounds", "1", "prompt-compare.md"))


# ---------- M7: conditional skeptic follow-up ----------

def skeptic_reply(confirmed=None, retracted=None, notes=""):
    return json.dumps({"confirmed": confirmed or [], "retracted": retracted or [], "notes": notes})


class M7Skeptic(Fixture):
    def _trigger(self, compare_text, fname):
        make_shots(self.run, "0")
        run_cli("start", self.run, "--golden")
        run_cli("finish", self.run, "0", self.write("r0.txt", score_reply()))
        make_shots(self.run, "1", rgb=(10, 20, 30))
        run_cli("start", self.run, "--golden")
        return run_cli("finish", self.run, "1", "--compare", self.write(fname, compare_text))

    def _sk(self, text, fname="sk.txt"):
        return run_cli("finish", self.run, "1", "--skeptic", self.write(fname, text))

    def test_same_nothing_concrete_reverts_clean(self):
        code, out = self._trigger(compare_with("same", []), "s.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("skeptic", out.lower())
        code, out = self._sk(skeptic_reply())
        self.assertEqual(code, 1)
        self.assertIn("clean same", out)

    def test_same_with_confirmed_regression_reverts_quoting_evidence(self):
        self._trigger(compare_with("same", []), "s2.txt")
        sk = skeptic_reply(confirmed=[{"evidence": "A: header", "what": "overlaps the title"}])
        code, out = self._sk(sk, "sk2.txt")
        self.assertEqual(code, 1)
        self.assertIn("overlaps the title", out)

    def test_single_regression_retracted_keeps(self):
        reply = compare_with("A", [{"worse_in": "A", "evidence": "A: tabs", "what": "crowded"}])
        code, out = self._trigger(reply, "sr.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("skeptic", out.lower())
        sk = skeptic_reply(retracted=[{"evidence": "A: tabs", "why": "B is equally crowded"}])
        code, out = self._sk(sk, "sk3.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())
        self.assertEqual(hc.last_kept(self.run), "1")

    def test_single_regression_confirmed_reverts(self):
        reply = compare_with("A", [{"worse_in": "A", "evidence": "A: tabs", "what": "crowded"}])
        self._trigger(reply, "sr2.txt")
        sk = skeptic_reply(confirmed=[{"evidence": "A: tabs", "what": "crowded"}])
        code, out = self._sk(sk, "sk4.txt")
        self.assertEqual(code, 1)
        self.assertIn("revert", out.lower())

    def test_skeptic_unparseable_block_is_pending(self):
        self._trigger(compare_with("same", []), "sp.txt")
        code, out = self._sk("no json here", "skp.txt")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("no JSON block", out)

    def test_skeptic_missing_evidence_is_pending(self):
        self._trigger(compare_with("same", []), "sp2.txt")
        code, out = self._sk(skeptic_reply(confirmed=[{"evidence": "A: x"}]), "skp2.txt")
        self.assertEqual(code, hc.PENDING)
        self.assertIn("skeptic evidence missing", out)

    def test_clean_keep_never_calls_the_skeptic(self):
        code, out = self._trigger(compare_with("A", []), "clean.txt")
        self.assertEqual(code, 0, out)
        self.assertIn("keep", out.lower())
        self.assertFalse(self.exists("rounds", "1", "skeptic-prompt.md"))


# ---------- M-api: the judge never shares the builder's model family ----------

class ApiGuard(unittest.TestCase):
    def _with_orch(self, value):
        old = os.environ.get("HILLCLIMB_ORCHESTRATOR")
        os.environ["HILLCLIMB_ORCHESTRATOR"] = value
        return old

    def _restore(self, old):
        if old is None:
            os.environ.pop("HILLCLIMB_ORCHESTRATOR", None)
        else:
            os.environ["HILLCLIMB_ORCHESTRATOR"] = old

    def test_gemini_refused_when_orchestrator_is_gemini(self):
        old = self._with_orch("gemini")
        try:
            with self.assertRaises(SystemExit):
                hc._call_vision_api("gemini", "p", [])
        finally:
            self._restore(old)

    def test_openai_refused_when_orchestrator_is_codex(self):
        old = self._with_orch("codex")
        try:
            with self.assertRaises(SystemExit):
                hc._call_vision_api("openai", "p", [])
        finally:
            self._restore(old)

    def test_openai_allowed_when_orchestrator_is_gemini(self):
        old = self._with_orch("gemini")
        try:
            # Different family: the guard must not fire. No key set, so the call
            # stops at the key check instead of the family guard - exit 2 either
            # way, but the refusal message must be absent (die() writes stderr).
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                with self.assertRaises(SystemExit):
                    hc._call_vision_api("openai", "p", [])
            self.assertNotIn("refused", err.getvalue())
            self.assertIn("OPENAI_API_KEY", err.getvalue())
        finally:
            self._restore(old)


# ---------- entry point ----------

if __name__ == "__main__":
    unittest.main(verbosity=2)
