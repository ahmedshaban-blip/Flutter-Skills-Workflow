#!/usr/bin/env python3
"""Stand-in for the `marionette` CLI, so the tests need no Flutter app.

FAKE_SCREEN  file holding the listing that get-interactive-elements prints
FAKE_LOG     file to append each invocation to
FAKE_ERROR   text to fail with (stderr `Error: ...`, exit 1)
FAKE_USAGE   if set, print usage and exit 0 for an unknown subcommand
"""
import os
import sys

argv = sys.argv[1:]
log = os.environ.get("FAKE_LOG")
if log:
    with open(log, "a") as f:
        f.write(" ".join(argv) + "\n")

if os.environ.get("FAKE_ERROR") and os.environ.get("FAKE_ERROR_ALWAYS", "1") == "1":
    sys.stderr.write("Error: %s\n" % os.environ["FAKE_ERROR"])
    sys.exit(1)

if "get-interactive-elements" in argv:
    path = os.environ.get("FAKE_SCREEN")
    if not path:
        sys.stderr.write("Error: no FAKE_SCREEN\n")
        sys.exit(1)
    with open(path) as f:
        sys.stdout.write(f.read())
    sys.exit(0)

LINES = {
    "tap": "Tapped element matching: {key: ds_primary_button}",
    "enter-text": "Entered text into element matching: {key: email_field}",
    "swipe": "Swiped left on element matching: {key: card_1}",
    "press-key": "Pressed key: enter",
    "press-back-button": "Back button pressed, route was popped",
}
for name, line in LINES.items():
    if name in argv:
        sys.stdout.write(line + "\n")
        sys.exit(0)

sys.stdout.write("Usage: marionette <command>\n")
sys.exit(0)
