#!/usr/bin/env python3
"""Tests for fp (flutter_pilot.py). No Flutter app and no marionette CLI needed.

Run:  python3 -m unittest discover -s test      (from the skill folder)
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, "scripts", "flutter_pilot.py")
FAKE = os.path.join(HERE, "fake_marionette.py")
FIX = os.path.join(HERE, "fixtures")
SCREEN = os.path.join(FIX, "screen_46.txt")
AFTER = os.path.join(FIX, "screen_after.txt")

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import flutter_pilot as fp  # noqa: E402


def read(path, newline=None):
    with open(path, encoding="utf-8", newline=newline) as f:
        return f.read()


class Run:
    """Runs the real script as a subprocess against the fake marionette."""

    def __init__(self, screen=SCREEN):
        self.tmp = tempfile.mkdtemp(prefix="fp-test-")
        self.log_path = os.path.join(self.tmp, "log.txt")
        self.env = dict(os.environ)
        self.env.update({
            "FP_MARIONETTE": FAKE,
            "FP_STATE": os.path.join(self.tmp, "state.json"),
            "FAKE_LOG": self.log_path,
            "FAKE_SCREEN": screen,
        })
        for k in ("FAKE_ERROR", "FAKE_USAGE"):
            self.env.pop(k, None)
        self.call("use", "http://127.0.0.1:8181/AbC=/")

    def init(self, *extra):
        return self.call("test", "init", self.app, "--patrol-source", "pub", *extra)

    def call(self, *args, screen=None, **env):
        e = dict(self.env)
        if screen is not None:
            e["FAKE_SCREEN"] = screen
        e.update(env)
        p = subprocess.run([sys.executable, SCRIPT] + list(args), env=e,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def log(self):
        try:
            return read(self.log_path).strip().splitlines()
        except OSError:
            return []


class TestParser(unittest.TestCase):
    def test_quotes_commas_and_escapes(self):
        # the real formatter does not escape quotes inside a value
        line = ('Type: Text, Key: "k,1", Text: "a "quoted", b\\nc", '
                'bounds: {"x":1,"y":2,"width":3,"height":4}')
        el = fp.normalize(fp.parse_line(line))
        self.assertEqual(el["t"], "Text")
        self.assertEqual(el["key"], "k,1")
        self.assertEqual(el["text"], 'a "quoted", b\nc')
        self.assertEqual(fp.bounds_sig(el["b"]), (1, 2, 3, 4))

    def test_plain_and_extra_props(self):
        line = ('Type: ElevatedButton, Key: "icon_button", enabled: "false", '
                'bounds: {"x":16,"y":534,"width":123,"height":48}')
        el = fp.normalize(fp.parse_line(line))
        self.assertEqual(el["t"], "ElevatedButton")
        self.assertEqual(el["p"]["enabled"], "false")

    def test_listing_count(self):
        text = read(SCREEN)
        declared = int(re.search(r"Found (\d+)", text).group(1))
        self.assertEqual(declared, 46)
        self.assertEqual(len(fp.parse_listing(text)), 46)

    def test_glyph_detection(self):
        self.assertTrue(fp.is_glyph(""))
        self.assertTrue(fp.is_glyph("\ue15f"))
        self.assertFalse(fp.is_glyph("Home"))


class TestCompaction(unittest.TestCase):
    def setUp(self):
        self.elements = fp.parse_listing(read(SCREEN))
        self.kept = fp.compact(self.elements)

    def test_drops_wrappers_and_glyphs(self):
        self.assertEqual(len(self.elements), 46)
        self.assertEqual(len(self.kept), 32)
        types = [(e["t"], e["key"]) for e in self.kept]
        self.assertNotIn(("GestureDetector", None), types[:3])
        self.assertFalse([t for t in types if t[0] == "RichText"])
        self.assertIn(("DsPrimaryButton", "ds_primary_button"), types)
        self.assertIn(("Radio<int>", "radio_1"), types)

    def test_pairing_folds_labels(self):
        paired = fp.pair_labels(self.kept)
        self.assertEqual(len(paired), 21)
        by_key = {e["key"]: e for e in paired if e["key"]}
        self.assertEqual(by_key["radio_1"]["pair"], "One")
        self.assertEqual(by_key["radio_2"]["pair"], "Two")
        self.assertEqual(by_key["radio_tile_3"]["pair"], "Three")
        self.assertEqual(by_key["ds_primary_button"]["pair"], "Primary")
        self.assertEqual(by_key["fruit_dropdown"]["pair"], "Apple")
        texts = [e.get("text") for e in paired]
        self.assertNotIn("One", texts)
        self.assertNotIn("Primary", texts)

    def test_pairing_keeps_a_title_out_of_the_back_button(self):
        paired = fp.pair_labels(self.kept)
        back = [e for e in paired if e["t"] == "BackButton"][0]
        self.assertIsNone(back["pair"])
        self.assertIn("Custom Widgets", [e.get("text") for e in paired])

    def test_pairing_never_folds_a_keyed_text(self):
        paired = fp.pair_labels(self.kept)
        last = [e for e in paired if e["key"] == "last_action"][0]
        self.assertIsNone(last["pair"])
        self.assertEqual(last["text"], "Last action: none")

    def test_line_format(self):
        line = fp.fmt({"ref": 1, "t": "Text", "key": "last_action", "id": None,
                       "text": "Last action: none", "pair": None, "b": None, "p": {}})
        self.assertEqual(line, '#1 Text key=last_action "Last action: none"')
        folded = fp.fmt({"ref": 12, "t": "Radio<int>", "key": "radio_1", "id": None,
                         "text": None, "pair": "One", "b": None, "p": {}})
        self.assertEqual(folded, '#12 Radio<int> key=radio_1 "One"')
        long = fp.fmt({"ref": 4, "t": "Text", "key": None, "id": None,
                       "text": "x" * 100, "pair": None, "b": None, "p": {}})
        self.assertLess(len(long), 80)
        self.assertIn("\u2026", long)


class TestSnap(unittest.TestCase):
    def test_snap_is_small_and_paired(self):
        r = Run()
        rc, out, err = r.call("snap")
        raw = read(SCREEN)
        self.assertEqual(rc, 0, err)
        self.assertTrue(out.startswith("snap 21/46"), out.splitlines()[:1])
        self.assertEqual(len(out.strip().splitlines()), 22)
        self.assertLess(len(out), len(raw) * 0.25, "snap should be <25% of the raw listing")
        self.assertNotIn("bounds", out)

    def test_no_pair_flag(self):
        r = Run()
        rc, out, err = r.call("snap", "--no-pair")
        self.assertTrue(out.startswith("snap 32/46"), out.splitlines()[:1])
        self.assertIn("Radio<int> key=radio_1", out)
        self.assertIn('Text "One"', out)

    def test_bounds_flag(self):
        r = Run()
        rc, out, err = r.call("snap", "--bounds")
        self.assertIn("@16,164,90x44", out)

    def test_find_matches_a_folded_label(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("find", "one")
        self.assertEqual(rc, 0)
        self.assertIn('#12 Radio<int> key=radio_1 "One"', out)
        self.assertEqual(r.call("find", "zzz")[1].strip(), "none")


class TestRefs(unittest.TestCase):
    def test_same_screen_twice_is_identical(self):
        r = Run()
        rc, first, _ = r.call("snap")
        rc, again, _ = r.call("snap")
        self.assertEqual(first, again)

    def test_ref_survives_a_changed_label(self):
        r = Run()
        rc, first, _ = r.call("snap")
        before = {}
        for line in first.strip().splitlines()[1:]:
            ref, rest = line.split(" ", 1)
            before[rest] = ref
        r.env["FAKE_SCREEN"] = AFTER
        rc, out, err = r.call("snap")
        self.assertEqual(rc, 0, err)
        after = {}
        for line in out.strip().splitlines()[1:]:
            ref, rest = line.split(" ", 1)
            after[rest] = ref
        for label, ref in after.items():
            if label in before and "Last action" not in label:
                self.assertEqual(before[label], ref, label)
        self.assertEqual(after['Text key=last_action "Last action: Primary"'], "#1")
        self.assertEqual(after['Text "Primary tapped"'], "#22")

    def test_text_only_row_keeps_ref_when_words_change(self):
        r = Run()
        r.call("snap")
        swapped = read(SCREEN).replace('Text: "Static tile"', 'Text: "Static tile v2"')
        path = os.path.join(r.tmp, "swapped.txt")
        with open(path, "w") as f:
            f.write(swapped)
        rc, out, err = r.call("snap", screen=path)
        self.assertIn('#8 Text "Static tile v2"', out)
        self.assertNotIn('"Static tile"', out)


class TestDelta(unittest.TestCase):
    def test_delta_after_action(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("tap", "#3", screen=AFTER)
        self.assertEqual(rc, 0, err)
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "ok #3")
        self.assertIn('- #8 Text "Static tile"', lines)
        self.assertIn('+ #22 Text "Primary tapped"', lines)
        # a changed row prints only what changed; the ref already has the type
        self.assertIn('~ #1 "Last action: Primary"', lines)
        self.assertLess(len(lines), 6, "a small change must not reprint the screen")

    def test_verbose_line_has_the_real_message(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("tap", "#3", "--verbose")
        self.assertEqual(out.splitlines()[0],
                         "ok tap #3 (Tapped element matching: {key: ds_primary_button})")

    def test_no_change(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("tap", "#3")
        self.assertEqual(out.strip().splitlines(), ["ok #3", "="])

    def test_full_screen_when_almost_everything_changed(self):
        r = Run()
        r.call("snap")
        small = os.path.join(r.tmp, "small.txt")
        with open(small, "w") as f:
            f.write('Found 2 interactive element(s):\n\n'
                    'Type: AppBar, Text: "Settings", bounds: {"x":0,"y":0,"width":400,"height":56}\n'
                    'Type: Text, Text: "Nothing here", bounds: {"x":16,"y":80,"width":200,"height":20}\n')
        rc, out, err = r.call("tap", "#3", screen=small)
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "ok #3")
        self.assertTrue(lines[1].startswith("full 2"), lines[1])

    def test_type_and_submit(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("type", "#1", "hello world", screen=AFTER)
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.splitlines()[0], "ok #1")
        r.call("type", "--focused", "hi", "--submit")
        log = "\n".join(r.log())
        self.assertIn("enter-text --key last_action --input hello world", log)
        self.assertIn("enter-text --focused --input hi", log)
        self.assertIn("press-key --key enter", log)

    def test_swipe_back_and_key(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("swipe", "#5", "up", "200")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.splitlines()[0], "ok #5")
        self.assertEqual(r.call("back")[1].splitlines()[0], "ok back")
        self.assertEqual(r.call("key", "enter", "--modifiers", "control")[1].splitlines()[0],
                         "ok key enter")
        log = "\n".join(r.log())
        self.assertIn("swipe --key ds_size_select --direction up --distance 200", log)
        self.assertIn("press-back-button", log)
        self.assertIn("press-key --key enter --modifiers control", log)

    def test_coordinate_swipe(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("swipe", "200,700", "200,200")
        self.assertEqual(rc, 0, err)
        self.assertIn("swipe --start-x 200 --start-y 700 --end-x 200 --end-y 200",
                      "\n".join(r.log()))

    def test_blind_selectors_need_no_snapshot(self):
        r = Run()
        rc, out, err = r.call("tap", "--key", "ds_secondary_button")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.splitlines()[0], "ok ds_secondary_button")
        rc, out, err = r.call("tap", "--text", "Save")
        self.assertEqual(out.splitlines()[0], "ok Save")
        log = "\n".join(r.log())
        self.assertIn("tap --key ds_secondary_button", log)
        self.assertIn("tap --text Save", log)


class TestRun(unittest.TestCase):
    def test_two_steps_one_diff(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("run", "tap #3; type #1 hi", screen=AFTER)
        self.assertEqual(rc, 0, err)
        lines = out.strip().splitlines()
        self.assertEqual(lines[0], "ok 1 #3")
        self.assertEqual(lines[1], "ok 2 #1")
        self.assertEqual(len([l for l in lines if l.startswith(("- ", "+ ", "~ "))]), 3)
        self.assertNotIn("snap ", out)
        log = "\n".join(r.log())
        # snap + one screen read per step, so a bad step is caught where it broke
        self.assertEqual(log.count("get-interactive-elements"), 3)

    def test_steps_as_separate_arguments(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("run", "tap #3", "back")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip().splitlines()[:2], ["ok 1 #3", "ok 2 back"])

    def test_unknown_step(self):
        r = Run()
        rc, out, err = r.call("run", "frobnicate #1")
        self.assertEqual(rc, 2)
        self.assertIn("unknown step", err)

    def test_failing_step_stops_and_reports(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("run", "tap #99; back", FAKE_ERROR="tap exploded")
        self.assertEqual(rc, 1)
        self.assertIn("step 1", err)
        self.assertNotIn("ok back", out)

    def test_snap_step_inside_run(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("run", "tap #3; snap; tap #1", screen=AFTER)
        self.assertEqual(rc, 0, err)
        self.assertIn("ok 3 #1", out)
        # the fixture never changes under a static screen, so step 3 is flagged
        self.assertIn("! step 3 (tap) changed nothing", out)


class TestSetupApp(unittest.TestCase):
    PUBSPEC = ("name: demo\n"
               "environment:\n"
               '  sdk: ">=3.6.0 <4.0.0"\n'
               "\n"
               "dependencies:\n"
               "  flutter:\n"
               "    sdk: flutter\n"
               "  http: ^1.2.0\n"
               "\n"
               "dev_dependencies:\n"
               "  flutter_test:\n"
               "    sdk: flutter\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fp-app-")
        self.app = os.path.join(self.tmp, "my_app")
        self.pkg = os.path.join(self.tmp, "flutter-pilot", "packages", "pilot_flutter")
        os.makedirs(os.path.join(self.app, "lib"))
        os.makedirs(os.path.join(self.pkg, "lib"))
        self.write("pubspec.yaml", self.PUBSPEC)
        self.write("lib/main.dart",
                   "import 'package:flutter/material.dart';\n"
                   "import 'package:demo/app.dart';\n"
                   "\n"
                   "void main() {\n"
                   "  runApp(const App());\n"
                   "}\n")
        self.env = dict(os.environ)
        self.env.update({"FP_STATE": os.path.join(self.tmp, "state.json"),
                         "FP_MARIONETTE": FAKE})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.app, rel)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def path(self, rel):
        return os.path.join(self.app, rel)

    def call(self, *args):
        p = subprocess.run([sys.executable, SCRIPT, "setup-app", self.app,
                            "--package", self.pkg] + list(args),
                           env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=60)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def test_plain_app_gets_both_pieces(self):
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: added", out)
        self.assertIn("lib/main.dart: added", out)
        pub = read(self.path("pubspec.yaml"))
        rel = os.path.relpath(self.pkg, self.app).replace(os.sep, "/")
        self.assertIn("  pilot_flutter:\n    path: %s\n" % rel, pub)
        main = read(self.path("lib/main.dart"))
        self.assertIn("import 'package:pilot_flutter/pilot_flutter.dart';", main)
        self.assertIn("if (kDebugMode) {\n    PilotBinding.ensureInitialized();\n  }", main)
        self.assertIn("runApp(const App());", main)
        self.assertNotIn("WidgetsFlutterBinding", main)

    def test_one_line_main_stays_readable(self):
        self.write("lib/main.dart",
                   "import 'package:flutter/material.dart';\n"
                   "void main() { runApp(const App()); }\n")
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        main = read(self.path("lib/main.dart"))
        self.assertIn("\n runApp(const App()); }\n", main)

    def test_second_run_changes_nothing(self):
        self.call()
        before = (read(self.path("pubspec.yaml")), read(self.path("lib/main.dart")))
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: ok", out)
        self.assertIn("lib/main.dart: ok", out)
        self.assertIn("setup-app: nothing to change", out)
        self.assertNotIn("+++", out)
        self.assertEqual(before, (read(self.path("pubspec.yaml")), read(self.path("lib/main.dart"))))

    def test_existing_widgets_binding_is_replaced(self):
        self.write("lib/main.dart",
                   "import 'package:flutter/material.dart';\n"
                   "\n"
                   "void main() {\n"
                   "  WidgetsFlutterBinding.ensureInitialized();\n"
                   "  runApp(const App());\n"
                   "}\n")
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        main = read(self.path("lib/main.dart"))
        self.assertEqual(main.count("ensureInitialized"), 2)
        self.assertIn("} else {\n    WidgetsFlutterBinding.ensureInitialized();\n  }", main)

    def test_another_binding_is_left_alone(self):
        original = ("import 'package:flutter/material.dart';\n"
                    "import 'package:sentry_flutter/sentry_flutter.dart';\n"
                    "\n"
                    "void main() {\n"
                    "  SentryFlutter.ensureInitialized();\n"
                    "  runApp(const App());\n"
                    "}\n")
        self.write("lib/main.dart", original)
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        self.assertIn("lib/main.dart: warn", out)
        self.assertIn("PilotBindingMixin", out)
        self.assertEqual(read(self.path("lib/main.dart")), original)
        self.assertIn("pubspec.yaml: added", out)

    def test_wrong_path_is_reported_not_rewritten(self):
        pub = self.PUBSPEC.replace(
            "  http: ^1.2.0\n",
            "  http: ^1.2.0\n  pilot_flutter:\n    path: ../somewhere/else\n")
        self.write("pubspec.yaml", pub)
        rc, out, err = self.call()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: warn", out)
        self.assertEqual(read(self.path("pubspec.yaml")), pub)

    def test_correct_path_is_ok(self):
        rel = os.path.relpath(self.pkg, self.app).replace(os.sep, "/")
        pub = self.PUBSPEC.replace(
            "  http: ^1.2.0\n",
            "  http: ^1.2.0\n  pilot_flutter:\n    path: %s\n" % rel)
        self.write("pubspec.yaml", pub)
        rc, out, err = self.call()
        self.assertIn("pubspec.yaml: ok (pilot_flutter -> %s)" % rel, out)
        self.assertEqual(read(self.path("pubspec.yaml")), pub)

    def test_dry_run_writes_nothing(self):
        before = (read(self.path("pubspec.yaml")), read(self.path("lib/main.dart")))
        rc, out, err = self.call("--dry-run")
        self.assertEqual(rc, 0, err)
        self.assertIn("would change (dry run)", out)
        self.assertEqual(before, (read(self.path("pubspec.yaml")), read(self.path("lib/main.dart"))))

    def test_crlf_is_preserved(self):
        self.write("lib/main.dart",
                   "import \"package:flutter/material.dart\";\r\n"
                   "\r\n"
                   "void main() {\r\n"
                   "  runApp(const App());\r\n"
                   "}\r\n")
        self.call()
        main = read(self.path("lib/main.dart"), newline="")
        self.assertNotIn("\n", main.replace("\r\n", ""))
        self.assertIn("import \"package:pilot_flutter/pilot_flutter.dart\";\r\n", main)
        # kDebugMode is in foundation.dart; material.dart does not re-export it
        self.assertIn("import \"package:flutter/foundation.dart\";\r\n", main)

    def test_missing_folder(self):
        p = subprocess.run([sys.executable, SCRIPT, "setup-app", os.path.join(self.tmp, "nope")],
                           env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"no such folder", p.stderr)


class TestPatrol(unittest.TestCase):
    PUBSPEC = ("name: demo_app\n"
               "environment:\n"
               '  sdk: ">=3.6.0 <4.0.0"\n'
               "\n"
               "dependencies:\n"
               "  flutter:\n"
               "    sdk: flutter\n"
               "\n"
               "dev_dependencies:\n"
               "  flutter_test:\n"
               "    sdk: flutter\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="fp-patrol-")
        self.app = os.path.join(self.tmp, "demo_app")
        for d in ("lib", "android/app", "ios/Runner.xcodeproj"):
            os.makedirs(os.path.join(self.app, d), exist_ok=True)
        self.write("pubspec.yaml", self.PUBSPEC)
        self.write("lib/main.dart",
                   "import 'package:flutter/material.dart';\n"
                   "import 'package:demo_app/app.dart';\n"
                   "\n"
                   "void main() {\n"
                   "  runApp(const MyApp());\n"
                   "}\n")
        self.write("lib/app.dart",
                   "import 'package:flutter/material.dart';\n"
                   "\n"
                   "class MyApp extends StatelessWidget {\n"
                   "  const MyApp({super.key});\n"
                   "  @override\n"
                   "  Widget build(BuildContext context) => const SizedBox();\n"
                   "}\n")
        self.write("android/app/build.gradle.kts",
                   'android {\n  defaultConfig {\n    applicationId = "com.demo.app"\n  }\n}\n')
        self.write("ios/Runner.xcodeproj/project.pbxproj",
                   "\tPRODUCT_BUNDLE_IDENTIFIER = com.demo.app;\n"
                   "\tPRODUCT_BUNDLE_IDENTIFIER = com.demo.app.RunnerTests;\n")
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin, exist_ok=True)
        os.symlink(os.path.join(HERE, "fake_patrol.py"), os.path.join(self.bin, "patrol"))
        self.env = dict(os.environ)
        self.env.update({
            "FP_MARIONETTE": FAKE,
            "FP_STATE": os.path.join(self.tmp, "state.json"),
            "FAKE_SCREEN": SCREEN,
            "FAKE_LOG": os.path.join(self.tmp, "marionette.log"),
            "FAKE_PATROL_LOG": os.path.join(self.tmp, "patrol.log"),
            "PATH": self.bin + os.pathsep + os.environ.get("PATH", ""),
        })
        self.env.pop("FAKE_PATROL_FAIL", None)
        self.call("use", "http://127.0.0.1:8181/AbC=/")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.app, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def read(self, rel, newline=None):
        with open(os.path.join(self.app, rel), encoding="utf-8", newline=newline) as f:
            return f.read()

    def init(self, *extra):
        return self.call("test", "init", self.app, "--patrol-source", "pub", *extra)

    def call(self, *args, screen=None, **env):
        e = dict(self.env)
        if screen is not None:
            e["FAKE_SCREEN"] = screen
        e.update(env)
        p = subprocess.run([sys.executable, SCRIPT] + list(args), env=e,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
        return p.returncode, p.stdout.decode(), p.stderr.decode()

    def record(self, name, *steps, screen=None, record_args=()):
        # refs come from a snapshot of the screen the flow starts on
        self.assertEqual(self.call("snap", screen=SCREEN)[0], 0)
        rc, out, err = self.call("test", "record", name, *record_args)
        self.assertEqual(rc, 0, err)
        for step in steps:
            rc, out, err = self.call(*step, screen=screen)
            self.assertEqual(rc, 0, err)
        return self.call("test", "stop")

    # ---- init

    def test_init_adds_every_piece_once(self):
        rc, out, err = self.init()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: added (added patrol (pub) to dev_dependencies)", out)
        self.assertIn("patrol section", out)
        self.assertIn("patrol_test/: added", out)
        self.assertIn("patrol_cli: ok", out)
        pub = self.read("pubspec.yaml")
        self.assertIn("dev_dependencies:\n  patrol: ^", pub)
        self.assertIn("patrol:\n  app_name: demo_app\n", pub)
        self.assertIn("  android:\n    package_name: com.demo.app\n", pub)
        self.assertIn("  ios:\n    bundle_id: com.demo.app\n", pub)
        self.assertTrue(os.path.isdir(os.path.join(self.app, "patrol_test")))
        self.assertIn("app widget: MyApp", out)

    def test_init_is_idempotent(self):
        self.init()
        before = self.read("pubspec.yaml")
        rc, out, err = self.init()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: ok", out)
        self.assertIn("patrol_test/: ok", out)
        self.assertIn("test init: nothing to change", out)
        self.assertEqual(before, self.read("pubspec.yaml"))

    def test_init_leaves_a_broken_section_alone(self):
        section = "\npatrol:\n  app_name: demo_app\n"
        self.write("pubspec.yaml", self.PUBSPEC + section)
        rc, out, err = self.init()
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: warn", out)
        self.assertIn("package_name", out)
        # the dependency is added, the section the app already had is untouched
        self.assertTrue(self.read("pubspec.yaml").endswith(section))
        self.assertEqual(self.read("pubspec.yaml").count("patrol:"), 2)

    def test_init_dry_run_writes_nothing(self):
        before = self.read("pubspec.yaml")
        rc, out, err = self.init("--dry-run")
        self.assertEqual(rc, 0, err)
        self.assertIn("would change (dry run)", out)
        self.assertEqual(before, self.read("pubspec.yaml"))
        self.assertFalse(os.path.isdir(os.path.join(self.app, "patrol_test")))

    def test_init_asks_for_the_patrol_source_once(self):
        before = self.read("pubspec.yaml")
        rc, out, err = self.call("test", "init", self.app)
        self.assertEqual(rc, 3)
        self.assertIn("patrol source: fork", out)
        self.assertIn("pub = pub.dev", out)
        self.assertIn("--patrol-source", out)
        self.assertEqual(before, self.read("pubspec.yaml"))
        self.assertFalse(os.path.isdir(os.path.join(self.app, "patrol_test")))

    def test_fork_source_writes_a_git_dependency(self):
        rc, out, err = self.call("test", "init", self.app, "--patrol-source", "fork")
        self.assertEqual(rc, 0, err)
        pub = self.read("pubspec.yaml")
        self.assertIn("  patrol:\n    git:\n      url: https://github.com/", pub)
        self.assertIn("      ref: patrol-v4.12.0\n", pub)
        self.assertIn("      path: packages/patrol\n", pub)

    def test_source_switch_rewrites_the_entry_once(self):
        self.call("test", "init", self.app, "--patrol-source", "fork")
        rc, out, err = self.call("test", "init", self.app, "--patrol-source", "pub")
        self.assertEqual(rc, 0, err)
        self.assertIn("pubspec.yaml: changed (switched patrol to pub)", out)
        pub = self.read("pubspec.yaml")
        self.assertEqual(pub.count("patrol:"), 2)      # dev_dependencies + the patrol: section
        self.assertIn("  patrol: ^4.12.0\n", pub)
        self.assertNotIn("git:", pub)

    def test_stored_source_is_not_asked_again(self):
        self.init()
        rc, out, err = self.call("test", "init", self.app)
        self.assertEqual(rc, 0, err)
        self.assertNotIn("patrol source:", out)
        self.assertIn("pubspec.yaml: ok", out)

    # ---- record / gen

    def test_record_needs_init(self):
        rc, out, err = self.call("test", "record", "login")
        self.assertEqual(rc, 2)
        self.assertIn("fp test init", err)

    def test_record_and_generate(self):
        self.init()
        rc, out, err = self.record("login", ["tap", "#3"], screen=AFTER)
        self.assertEqual(rc, 0, err)
        self.assertIn("saved login", out)
        rc, out, err = self.call("test", "gen", "login")
        self.assertEqual(rc, 0, err)
        src = self.read("patrol_test/login_test.dart")
        self.assertIn("import 'package:patrol/patrol.dart';", src)
        self.assertIn("import 'package:demo_app/app.dart';", src)
        self.assertIn("await $.pumpWidgetAndSettle(const MyApp());", src)
        self.assertIn("await $(#ds_primary_button).tap();", src)
        self.assertIn("expect(await $('Primary tapped').waitUntilVisible(), findsOneWidget);", src)
        self.assertNotIn("#3", src)          # selectors, never refs
        self.assertTrue(fp.balanced_dart(src))
        self.assertEqual(src.count("patrolTest("), 1)

    def test_generated_code_has_no_tabs_or_stub_markers(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        src = self.read("patrol_test/login_test.dart")
        self.assertNotIn("\t", src)
        self.assertNotIn("None", src)
        self.assertTrue(src.endswith("}\n"))

    def test_key_text_and_coordinates_become_finders(self):
        self.init()
        self.record("mixed", ["tap", "--text", "Primary"],
                    ["tap", "--x", "200", "--y", "400"], ["back"])
        self.call("test", "gen", "mixed")
        src = self.read("patrol_test/mixed_test.dart")
        self.assertIn("await $('Primary').tap();", src)
        self.assertIn("await $.tester.tapAt(const Offset(200, 400));", src)
        self.assertIn("await $.tester.binding.handlePopRoute();", src)

    def test_keyboard_and_swipe_become_tester_calls(self):
        self.init()
        self.record("keys", ["swipe", "#5", "up", "200"],
                    ["key", "a", "--modifiers", "control"])
        self.call("test", "gen", "keys")
        src = self.read("patrol_test/keys_test.dart")
        self.assertIn("await $.tester.dragFrom(const Offset(", src)
        self.assertIn("await $.tester.sendKeyDownEvent(LogicalKeyboardKey.controlLeft);", src)
        self.assertIn("await $.tester.sendKeyEvent(LogicalKeyboardKey.keyA);", src)
        self.assertIn("await $.tester.sendKeyUpEvent(LogicalKeyboardKey.controlLeft);", src)
        self.assertIn("import 'package:flutter/services.dart';", src)

    def test_odd_key_falls_back_to_a_value_key(self):
        self.init()
        self.record("odd", ["tap", "--key", "item-3"])
        self.call("test", "gen", "odd")
        src = self.read("patrol_test/odd_test.dart")
        self.assertIn("$(find.byKey(const ValueKey('item-3'))).tap()", src)

    def test_generated_dart_is_format_clean(self):
        if not shutil.which("dart"):
            self.skipTest("no Dart SDK on PATH")
        self.init()
        self.record("fmt", ["tap", "#3"], ["swipe", "#5", "up", "200"],
                    ["key", "enter"], screen=AFTER)
        self.call("test", "gen", "fmt")
        target = os.path.join(self.app, "patrol_test", "fmt_test.dart")
        p = subprocess.run([shutil.which("dart"), "format", "--output=none",
                            "--set-exit-if-changed", target],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(p.returncode, 0, p.stdout.decode())

    def test_back_step_carries_the_analyzer_ignore(self):
        self.init()
        self.record("nav", ["back"])
        self.call("test", "gen", "nav")
        src = self.read("patrol_test/nav_test.dart")
        # dart format may re-indent the line, so compare stripped lines
        lines = [line.strip() for line in src.splitlines()]
        i = lines.index("// ignore: invalid_use_of_protected_member, "
                        "invalid_use_of_visible_for_testing_member")
        self.assertEqual(lines[i + 1], "await $.tester.binding.handlePopRoute();")

    def test_imports_match_what_the_file_uses(self):
        self.init()
        self.record("plain", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "plain")
        src = self.read("patrol_test/plain_test.dart")
        self.assertIn("import 'package:flutter_test/flutter_test.dart';", src)  # expect
        self.assertNotIn("flutter/services.dart", src)
        self.assertNotIn("dart:ui", src)
        self.assertNotIn("flutter/material.dart", src)

        self.record("keys", ["swipe", "#5", "up", "200"], ["key", "enter"])
        self.call("test", "gen", "keys")
        src = self.read("patrol_test/keys_test.dart")
        self.assertIn("import 'package:flutter/services.dart';", src)
        # services already puts Offset in scope, so dart:ui would be unnecessary
        self.assertNotIn("dart:ui", src)
        self.assertNotIn("flutter/material.dart", src)
        self.assertNotIn("flutter/widgets.dart", src)
        self.assertNotIn("flutter_test/flutter_test.dart", src)   # no expect, no find.

        self.record("coords", ["tap", "--x", "200", "--y", "400"])
        self.call("test", "gen", "coords")
        src = self.read("patrol_test/coords_test.dart")
        self.assertIn("import 'dart:ui' show Offset;", src)
        self.assertNotIn("flutter/services.dart", src)

    def test_identifier_selector_uses_a_semantics_finder(self):
        self.init()
        self.record("ids", ["tap", "--id", "login_form"])
        self.call("test", "gen", "ids")
        src = self.read("patrol_test/ids_test.dart")
        self.assertIn("$(find.bySemanticsIdentifier('login_form')).tap()", src)
        self.assertIn("import 'package:flutter_test/flutter_test.dart';", src)

    def test_success_anchor_is_appended(self):
        self.init()
        rc, out, err = self.record("login", ["tap", "#3"], screen=AFTER,
                                   record_args=["--success", "Welcome"])
        self.assertEqual(rc, 0, err)
        self.call("test", "gen", "login")
        src = self.read("patrol_test/login_test.dart")
        self.assertIn("expect(await $('Welcome').waitUntilVisible(), findsOneWidget);", src)

    def test_one_off_generates_nothing(self):
        self.init()
        self.record("look", ["tap", "#3"], screen=AFTER, record_args=["--one-off"])
        rc, out, err = self.call("test", "gen", "look")
        self.assertEqual(rc, 2)
        self.assertIn("one-off", err)
        self.assertFalse(os.path.exists(os.path.join(self.app, "patrol_test/look_test.dart")))

    def test_device_is_stored_and_passed_to_patrol(self):
        self.init("--device", "emulator-5554")
        self.assertIn("device=emulator-5554", self.call("test", "init", self.app)[1])
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        self.call("test", "run", "login")
        self.assertIn("--device emulator-5554", read(self.env["FAKE_PATROL_LOG"]))

    def test_gen_refuses_to_overwrite_without_force(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        rc, out, err = self.call("test", "gen", "login")
        self.assertEqual(rc, 2)
        self.assertIn("--force", err)
        rc, out, err = self.call("test", "gen", "login", "--force")
        self.assertEqual(rc, 0, err)

    def test_run_while_recording_is_refused(self):
        self.init()
        self.call("test", "record", "login")
        rc, out, err = self.call("run", "tap #3")
        self.assertEqual(rc, 2)
        self.assertIn("recording", err)

    def test_stop_without_steps_saves_nothing(self):
        self.init()
        self.call("test", "record", "empty")
        rc, out, err = self.call("test", "stop")
        self.assertEqual(rc, 2)
        self.assertIn("nothing was recorded", err)
        self.assertEqual(self.call("test", "list")[1].strip(), "no flows; run: fp test record <name>")

    # ---- run

    def test_run_reports_pass(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        rc, out, err = self.call("test", "run", "login")
        self.assertEqual(rc, 0, err)
        self.assertEqual(out.strip().splitlines()[-1], "pass login (0s)")
        self.assertIn("warn: patrol", out)
        self.assertIn("session:", out)
        log = read(self.env["FAKE_PATROL_LOG"])
        self.assertIn("test --target patrol_test/login_test.dart", log)

    def test_run_reports_only_the_failing_assertion(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        rc, out, err = self.call("test", "run", "login", FAKE_PATROL_FAIL="1")
        self.assertEqual(rc, 1)
        self.assertIn("fail login", out)
        self.assertIn("Expected: exactly one matching candidate", out)
        self.assertIn('Found 0 widgets with text "Welcome"', out)
        verdict = [l for l in out.strip().splitlines() if l.startswith(("pass ", "fail "))]
        self.assertEqual(len(verdict), 1)
        self.assertLessEqual(len(verdict[0]), 200)

    def test_run_verbose_prints_the_log(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        rc, out, err = self.call("test", "run", "login", "--verbose")
        self.assertIn("All tests passed!", out)
        self.assertIn("pass login", out)

    def test_run_needs_a_generated_file(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        rc, out, err = self.call("test", "run", "login")
        self.assertEqual(rc, 2)
        self.assertIn("fp test gen login", err)

    def test_list(self):
        self.init()
        self.record("login", ["tap", "#3"], screen=AFTER)
        self.call("test", "gen", "login")
        rc, out, err = self.call("test", "list")
        self.assertIn("login", out)
        self.assertIn("generated", out)
        self.assertIn("1 steps", out)

    def test_test_without_a_subcommand_is_usage_only(self):
        rc, out, err = self.call("test")
        self.assertEqual(rc, 0)
        self.assertIn("fp test init", out)


class TestSkillFrontmatter(unittest.TestCase):
    """The frontmatter is YAML an agent reads before anything else."""

    def block(self):
        src = read(os.path.join(ROOT, "SKILL.md"))
        self.assertTrue(src.startswith("---\n"), "SKILL.md must start with ---")
        end = src.index("\n---\n", 4)
        return src[4:end]

    def test_frontmatter_is_two_clean_keys(self):
        block = self.block()
        self.assertNotIn("\t", block, "tabs are not YAML")
        keys = []
        unquoted = None
        for line in block.splitlines():
            if not line.strip():
                continue
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$", line)
            if line.startswith((" ", "\t")) or m is None:
                # a continuation of the previous value: a plain scalar still
                # may not contain ': ', which is what broke GitHub's parser
                if unquoted:
                    self.assertNotIn(": ", line.strip(),
                                     "unquoted ': ' inside the value of %r" % unquoted)
                self.assertIsNotNone(m or unquoted, "not a `key: value` line: %r" % line)
                continue
            key, value = m.group(1), m.group(2).strip()
            keys.append(key)
            self.assertTrue(value, "%s has no value" % key)
            quoted = len(value) > 1 and value[0] == value[-1] and value[0] in "'\""
            if quoted:
                unquoted = None
                continue
            unquoted = key
            self.assertNotIn(": ", value,
                             "unquoted ': ' in %s - quote it or use ' - '" % key)
        self.assertEqual(keys, ["name", "description"],
                         "frontmatter keys must be exactly name and description")

    def test_frontmatter_parses_with_yaml_when_available(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML is not installed")
        data = yaml.safe_load(self.block())
        self.assertEqual(set(data), {"name", "description"})
        self.assertEqual(data["name"], "flutter-pilot")
        self.assertTrue(data["description"].strip())


class TestWrapper(unittest.TestCase):
    def test_symlinked_wrapper_finds_its_script(self):
        if os.name == "nt":
            self.skipTest("posix wrapper")
        tmp = tempfile.mkdtemp(prefix="fp-link-")
        link = os.path.join(tmp, "fp")
        os.symlink(os.path.join(ROOT, "fp"), link)
        p = subprocess.run([link, "version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout.decode().strip(), "fp " + fp.VERSION)


class TestFailures(unittest.TestCase):
    def test_bad_ref(self):
        r = Run()
        r.call("snap")
        rc, out, err = r.call("tap", "#99")
        self.assertEqual(rc, 2)
        self.assertEqual(out, "")
        self.assertTrue(err.startswith("err: no ref #99"), err)

    def test_marionette_error_is_one_line(self):
        r = Run()
        rc, out, err = r.call("snap", FAKE_ERROR="Connection refused: 127.0.0.1:8181")
        self.assertEqual(rc, 1)
        self.assertEqual(err.strip(), "err: Connection refused: 127.0.0.1:8181")
        self.assertNotIn("Traceback", err)

    def test_exit_zero_without_a_listing_is_a_failure(self):
        r = Run()
        rc, out, err = r.call("snap", FAKE_SCREEN="")
        self.assertNotEqual(rc, 0)

    def test_unknown_command(self):
        r = Run()
        rc, out, err = r.call("frobnicate")
        self.assertEqual(rc, 2)
        self.assertIn("unknown command", err)

    def test_no_target(self):
        tmp = tempfile.mkdtemp()
        env = {"FP_MARIONETTE": FAKE, "FP_STATE": os.path.join(tmp, "s.json")}
        p = subprocess.run([sys.executable, SCRIPT, "snap"], env={**os.environ, **env},
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(p.returncode, 2)
        self.assertIn(b"fp use", p.stderr)

    def test_state_offline(self):
        r = Run()
        rc, out, err = r.call("state")
        self.assertEqual(rc, 0)
        self.assertIn("no snapshot", out)
        r.call("snap")
        self.assertIn("refs=21", r.call("state")[1])
        self.assertEqual(r.call("state", "--check")[1].strip(), "refs=21 changed=0")


class TestReplay(unittest.TestCase):
    def test_replay_argv_maps_all_actions(self):
        self.assertEqual(
            fp.replay_argv({"action": "tap", "selector": {"key": "login_btn"}}),
            [["tap", "--key", "login_btn"]],
        )
        self.assertEqual(
            fp.replay_argv({
                "action": "type",
                "selector": {"key": "email", "input": "a@b.io"},
                "submit": True,
            }),
            [
                ["enter-text", "--key", "email", "--input", "a@b.io"],
                ["press-key", "--key", "enter"],
            ],
        )
        self.assertEqual(
            fp.replay_argv({"action": "back", "selector": {}}),
            [["press-back-button"]],
        )
        self.assertEqual(
            fp.replay_argv({"action": "key", "selector": {"key": "enter", "modifiers": "shift"}}),
            [["press-key", "--key", "enter", "--modifiers", "shift"]],
        )
        self.assertEqual(
            fp.replay_argv({
                "action": "swipe",
                "selector": {},
                "from": [200, 700],
                "to": [200, 200],
            }),
            [["swipe", "--start-x", "200", "--start-y", "700", "--end-x", "200", "--end-y", "200"]],
        )

    def test_replay_checks_start_screen_and_passes(self):
        tmp = tempfile.mkdtemp(prefix="fp-replay-")
        st_path = os.path.join(tmp, "state.json")
        orig_env = os.environ.get("FP_STATE")
        os.environ["FP_STATE"] = st_path
        try:
            fp.save_flow({
                "name": "demo",
                "start_expect": "Login",
                "success": "Home",
                "steps": [
                    {"action": "tap", "selector": {"key": "submit"}, "expect": "Home"},
                ],
            })
            st = {"target": {"value": "http://127.0.0.1:8181/"}, "sessions": {}}
            calls = []
            screens = [
                [{"text": "Login"}],
                [{"text": "Home"}],
            ]
            orig_refresh, orig_exec = fp.refresh, fp.execute
            fp.refresh = lambda *a, **k: (screens.pop(0), [], [], [], 1)
            fp.execute = lambda cmds, targs, timeout: (calls.append(cmds), "ok")[1]
            try:
                rc = fp.cmd_test_replay(st, fp.Args(["demo"], valued=("uri", "i", "timeout"),
                                                    boolean=("no-start-check", "verbose")))
            finally:
                fp.refresh, fp.execute = orig_refresh, orig_exec
            self.assertEqual(rc, 0)
            self.assertEqual(calls, [[["tap", "--key", "submit"]]])

            # Wrong start screen fails immediately before executing any step.
            fp.refresh = lambda *a, **k: ([{"text": "Settings"}], [], [], [], 1)
            try:
                with self.assertRaises(fp.Fail) as ctx:
                    fp.cmd_test_replay(st, fp.Args(["demo"], valued=("uri", "i", "timeout"),
                                                   boolean=("no-start-check", "verbose")))
                self.assertIn("not on start screen", ctx.exception.msg)
            finally:
                fp.refresh = orig_refresh
        finally:
            if orig_env is None:
                os.environ.pop("FP_STATE", None)
            else:
                os.environ["FP_STATE"] = orig_env
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ensure_gitignored_is_idempotent_and_respects_dry_run(self):
        tmp = tempfile.mkdtemp(prefix="fp-gi-")
        try:
            gi = os.path.join(tmp, ".gitignore")
            self.assertEqual(fp.ensure_gitignored(tmp, "patrol_test/", dry=True), ("added", True))
            self.assertFalse(os.path.exists(gi))

            self.assertEqual(fp.ensure_gitignored(tmp, "patrol_test/", dry=False), ("added", True))
            self.assertIn("patrol_test/", read(gi))

            self.assertEqual(fp.ensure_gitignored(tmp, "patrol_test/", dry=False), ("ok", False))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestAccuracyChecks(unittest.TestCase):
    """The checks that decide whether a run is allowed to call itself a pass."""

    def row(self, text, **props):
        r = {"t": "Text", "text": text, "pair": None, "b": None, "p": props}
        return r

    def test_hidden_text_is_not_a_pass(self):
        rows = [self.row("Welcome", visible="false")]
        self.assertEqual(fp.screen_check(rows, "Welcome"),
                         (False, "only on a hidden element"))
        self.assertTrue(fp.screen_check([self.row("Welcome")], "Welcome")[0])

    def test_duplicate_text_is_not_a_pass(self):
        rows = [self.row("Welcome"), self.row("Welcome")]
        ok, why = fp.screen_check(rows, "Welcome", 1)
        self.assertFalse(ok)
        self.assertIn("seen 2 times", why)
        self.assertTrue(fp.screen_check(rows, "Welcome", 2)[0])

    def test_disabled_text_still_counts(self):
        # a label inside a disabled control is still readable on screen
        self.assertTrue(fp.screen_check([self.row("Save", enabled="false")], "Save")[0])

    def test_a_stale_point_is_named(self):
        rows = [{"t": "DsTile", "text": "Info", "pair": None, "p": {},
                 "b": {"x": 16, "y": 300, "width": 100, "height": 20}}]
        step = {"action": "tap", "selector": {"x": 66, "y": 310},
                "at": {"t": "Text", "text": "Info"}}
        why = fp.coord_mismatch(rows, step)
        self.assertIn("now holds DsTile", why)
        step["at"] = {"t": "DsTile", "text": "Info"}
        self.assertIsNone(fp.coord_mismatch(rows, step))

    def test_a_point_with_nothing_under_it_is_named(self):
        step = {"action": "tap", "selector": {"x": 5, "y": 5}, "at": {"t": "Text", "text": "x"}}
        self.assertIn("holds nothing", fp.coord_mismatch([], step))

    def test_scoped_snap_keeps_out_of_scope_refs(self):
        import contextlib
        import io
        tmp = tempfile.mkdtemp(prefix="fp-scope-")
        orig_state, orig_fetch = os.environ.get("FP_STATE"), fp.fetch_listing
        os.environ["FP_STATE"] = os.path.join(tmp, "state.json")
        try:
            full = fp.parse_listing(read(SCREEN))
            subset = [e for e in full if e.get("key") == "ds_primary_button"]
            st = {"target": {"value": "http://127.0.0.1:8181/"}, "targets": {}}
            quiet = io.StringIO()
            fp.fetch_listing = lambda *a, **k: (len(full), full, None)
            with contextlib.redirect_stdout(quiet):
                fp.cmd_snap(st, fp.Args([]))
            key = "uri:http://127.0.0.1:8181/"
            before = len(fp.session(st, key)["els"])
            fp.fetch_listing = lambda *a, **k: (len(full), subset, None)
            quiet = io.StringIO()
            with contextlib.redirect_stdout(quiet):
                fp.cmd_snap(st, fp.Args(["--scope", "ds_primary_button"], valued=("scope",),
                                        boolean=("bounds", "raw", "no-pair"),
                                        multi=("scope",)))
            after = len(fp.session(st, key)["els"])
            self.assertEqual(before, after)          # nothing outside the scope was lost
            # the header and the one scoped row print; the other rows stay stored
            self.assertEqual(quiet.getvalue().count("\n"), 2)
            self.assertIn("scope=ds_primary_button", quiet.getvalue())
        finally:
            fp.fetch_listing = orig_fetch
            if orig_state is None:
                os.environ.pop("FP_STATE", None)
            else:
                os.environ["FP_STATE"] = orig_state
            shutil.rmtree(tmp, ignore_errors=True)


class TestWarnings(unittest.TestCase):
    def test_record_warns_without_success(self):
        r = Run()
        rc, out, err = r.call("test", "record", "login", "--patrol-source", "pub")
        # no test init yet: the command fails, which is its own message
        self.assertEqual(rc, 2)

    def test_record_warns_when_success_is_missing(self):
        t = TestPatrol("test_run_reports_pass")
        t.setUp()
        try:
            t.init()
            rc, out, err = t.call("test", "record", "login")
            self.assertEqual(rc, 0, err)
            self.assertIn("warn: no --success", out)
        finally:
            t.tearDown()

    def test_install_project_links_fp(self):
        tmp = tempfile.mkdtemp(prefix="fp-inst-")
        try:
            home = os.path.join(tmp, "home")
            os.makedirs(home)
            env = dict(os.environ)
            env.update({"HOME": home, "FP_BIN": os.path.join(tmp, "bin"),
                        "PATH": os.environ.get("PATH", "")})
            p = subprocess.run(["sh", os.path.join(ROOT, "fp-install.sh"), "--project", tmp],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue(os.path.islink(os.path.join(tmp, "bin", "fp")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestRetry(unittest.TestCase):
    """A route animation can make the first tap come back as a failed extension."""

    FAKE = """#!/usr/bin/env python3
import os, sys
argv = sys.argv[1:]
state = os.environ["FAKE_ONCE_STATE"]
n = 0
try:
    with open(state) as f:
        n = int(f.read().strip() or 0)
except OSError:
    n = 0
if "get-interactive-elements" in argv:
    sys.stdout.write(open(os.environ["FAKE_SCREEN"]).read())
    sys.exit(0)
if n == 0:
    with open(state, "w") as f:
        f.write("1")
    sys.stderr.write("Error: Extension marionette.tap failed\\n")
    sys.exit(1)
sys.stdout.write("Tapped element matching: {key: ds_primary_button}\\n")
sys.exit(0)
"""

    def test_a_failed_extension_is_retried_once_and_says_so(self):
        tmp = tempfile.mkdtemp(prefix="fp-retry-")
        try:
            fake = os.path.join(tmp, "fake.py")
            with open(fake, "w") as f:
                f.write(self.FAKE)
            os.chmod(fake, 0o755)
            env = dict(os.environ)
            env.update({
                "FP_MARIONETTE": fake,
                "FP_STATE": os.path.join(tmp, "state.json"),
                "FAKE_SCREEN": SCREEN,
                "FAKE_ONCE_STATE": os.path.join(tmp, "once"),
            })
            subprocess.run([sys.executable, SCRIPT, "use", "http://127.0.0.1:8181/AbC=/"],
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p = subprocess.run([sys.executable, SCRIPT, "tap", "--key", "ds_primary_button"],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            out = p.stdout.decode()
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("ok ds_primary_button (retry)", out)

            # a failure that is not a transient extension error is not retried
            os.unlink(os.path.join(tmp, "once"))
            env["FP_MARIONETTE"] = FAKE
            env["FAKE_ERROR"] = "no element found matching"
            p = subprocess.run([sys.executable, SCRIPT, "tap", "--key", "nope"],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(p.returncode, 1)
            self.assertIn("no element found matching", p.stderr.decode())
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
