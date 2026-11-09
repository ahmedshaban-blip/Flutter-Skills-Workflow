#!/usr/bin/env python
"""Portable bundle acceptance tests for local-code-review."""

from __future__ import annotations

import ast
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "review.py"


def load_engine():
    spec = importlib.util.spec_from_file_location("local_review_bundle_engine", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BundleAcceptanceTests(unittest.TestCase):
    def test_frontmatter_and_folder_name(self):
        content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---\n"))
        frontmatter, body = content[4:].split("\n---\n", 1)
        fields = {}
        for line in frontmatter.splitlines():
            if ":" in line and not line.startswith((" ", "\t")):
                key, value = line.split(":", 1)
                fields[key] = value.strip().strip('"')
        self.assertEqual(fields.get("name"), ROOT.name)
        self.assertTrue(fields.get("description", "").endswith("."))
        self.assertLessEqual(len(fields.get("description", "")), 60)
        self.assertIn("compatibility", fields)
        self.assertTrue(body.strip())

    def test_all_linked_bundle_files_exist(self):
        content = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        references = set(re.findall(r"`((?:references|schemas|templates)/[^`]+)`", content))
        self.assertTrue(references)
        for relative in references:
            self.assertTrue((ROOT / relative).is_file(), relative)

    def test_schema_example_and_runtime_versions_match(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        schema = json.loads((ROOT / "schemas" / "reviewer-result.schema.json").read_text(encoding="utf-8"))
        example = json.loads((ROOT / "templates" / "reviewer-result.example.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(example, schema)
        engine = load_engine()
        self.assertEqual(schema["properties"]["schema_version"]["const"], engine.REVIEW_SCHEMA_VERSION)
        self.assertEqual(example["schema_version"], engine.REVIEW_SCHEMA_VERSION)

    def test_python_39_syntax_compatibility(self):
        for path in sorted((ROOT / "scripts").glob("*.py")):
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path), feature_version=(3, 9))

    def test_git_minimum_is_available(self):
        completed = subprocess.run(["git", "--version"], capture_output=True, text=True, check=True, shell=False)
        match = re.search(r"(\d+)\.(\d+)", completed.stdout)
        self.assertIsNotNone(match)
        self.assertGreaterEqual(tuple(map(int, match.groups())), (2, 31))

    def test_antigravity_agent_is_complete(self):
        content = (ROOT / "templates" / "antigravity-local-reviewer.md").read_text(encoding="utf-8")
        self.assertTrue(content.startswith("---\n"))
        self.assertIn("tools:", content)
        self.assertIn("view_file", content)
        self.assertIn("grep_search", content)
        self.assertIn("Return only one JSON object", content)

    def test_no_generated_bytecode_or_machine_local_paths(self):
        for cache_dir in ROOT.rglob("__pycache__"):
            if cache_dir.is_dir():
                shutil.rmtree(cache_dir)
        self.assertFalse(list(ROOT.rglob("*.pyc")))
        self.assertFalse([path for path in ROOT.rglob("__pycache__") if path.is_dir()])
        for path in ROOT.rglob("*"):
            if path.resolve() == pathlib.Path(__file__).resolve():
                continue
            if path.is_file() and path.suffix.lower() in {".md", ".py", ".json"}:
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, r"C:\\Users\\|/home/[^/< ]+")

    def test_generated_bytecode_is_not_distribution_content(self):
        for cache in ROOT.rglob("__pycache__"):
            self.assertTrue(
                pathlib.Path(cache).resolve() == pathlib.Path(__file__).resolve().parent / "__pycache__",
                "compiled artifacts are allowed only in the transient test cache",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
