#!/usr/bin/env python3
"""Stand-in for the `patrol` CLI: prints a passing or failing run.

FAKE_PATROL_LOG  file to append each invocation to
FAKE_PATROL_FAIL if set, print a failing assertion and exit 1
"""
import os
import sys

argv = sys.argv[1:]
log = os.environ.get("FAKE_PATROL_LOG")
if log:
    with open(log, "a") as f:
        f.write("%s|%s\n" % (os.getcwd(), " ".join(argv)))

if os.environ.get("FAKE_PATROL_FAIL"):
    sys.stdout.write("00:01 +0 -1: some tests failed\n")
    sys.stdout.write("  Expected: exactly one matching candidate\n")
    sys.stdout.write('    Actual: _TextWidgetFinder:<Found 0 widgets with text "Welcome">\n')
    sys.exit(1)

sys.stdout.write("00:03 +1: All tests passed!\n")
sys.exit(0)
