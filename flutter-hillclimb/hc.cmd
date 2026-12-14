#!/usr/bin/env bash
# hc - short wrapper for hillclimb.py. No python path, no run-dir repetition.
#
#   hc preflight lib/features/checkout/         0-token static Flutter UI check
#   hc start [--scroll N] [--stitch] [--themes light,dark] [--fast] [--api gemini]
#   hc finish 1 --clip                          read reply from clipboard (or pass file)
#   hc finish 1 --compare --clip [--fast]       blind A/B comparison -> keep or revert
#   hc settle "Keep 4-tab bottom bar"           record a settled design decision
#   hc next | hc status | hc logs | hc html
#   hc use .hillclimb/checkout                  remember a different run dir
#   hc raw <anything>                           pass straight through to hillclimb.py
set -euo pipefail

self="${BASH_SOURCE[0]}"
if [ -L "$self" ]; then self="$(readlink -f "$self" 2>/dev/null || echo "$self")"; fi
here="$(cd "$(dirname "$self")" && pwd)"
script="$here/scripts/hillclimb.py"

[ -f "$script" ] || { echo "hc: cannot find scripts/hillclimb.py next to $here" >&2; exit 2; }

if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else echo "hc: python 3 is not on PATH" >&2; exit 2; fi

export HILLCLIMB_BIN="hc"   # so printed next-steps say "hc finish ..." not "hillclimb finish ..."
state=".hillclimb/.current"
RUN=".hillclimb/ui"
[ -f "$state" ] && RUN="$(cat "$state")"

usage() {
  cat <<'USAGE'
hc - Flutter UI hillclimb

  hc preflight <dart-path> [--strict]              0-token static Flutter UI check
  hc lint [--path lib] [--strict]                  free design lint (0 tokens), writes lint.json
  hc start [--scroll N] [--stitch] [--themes ...]  capture, resize, write prompt & copy to clipboard
  hc start --screen "Checkout" --criteria "clarity,layout,spacing" --themes light,dark   (first time)
  hc start --label final                           final score, reusing the last kept captures
  hc start --fast                                  blind A/B compare only (rounds >= 1 are compare-only)
  hc start --api gemini                            optional automated vision API call
  hc finish 0 <reply>                              the baseline score
  hc finish <round> --compare --clip [--fast]      save the blind comparison -> keep or revert
  hc finish <round> --skeptic <reply>              contested round: one skeptic follow-up, then keep or revert
  hc settle "<decision>" | --list | --clear        manage settled design decisions
  hc next | hc status | hc logs                    track progress & open findings
  hc html [round] [--kept N] [--embed] [--open]    before/after + diff heatmap in browser
  hc use <dir>                                     switch run dir (remembered)
  hc raw <args...>                                 anything else, passed to hillclimb.py

Run dir: .hillclimb/<screen>  (currently remembered as above)
USAGE
}

verb="${1:-}"
[ $# -gt 0 ] && shift || true

case "$verb" in
  ""|-h|--help|help)
    usage
    echo
    echo "current run dir: $RUN"
    if [ -f "$RUN/config.json" ]; then
      echo "next: $( "$PY" "$script" next "$RUN" 2>/dev/null || true )"
    fi
    ;;
  use)
    [ $# -ge 1 ] || { echo "hc use <run-dir>" >&2; exit 2; }
    mkdir -p .hillclimb
    printf '%s\n' "$1" > "$state"
    echo "run dir: $1"
    ;;
  start|finish|next|status|logs|settle)
    exec "$PY" "$script" "$verb" "$RUN" "$@"
    ;;
  preflight)
    exec "$PY" "$script" preflight "$@"
    ;;
  lint)
    exec "$PY" "$script" lint "$RUN" "$@"
    ;;
  html)
    # hc html [round] [--kept N] [--embed] [--open]
    round=""
    case "${1:-}" in
      ""|--*) ;;
      *) round="$1"; shift ;;
    esac
    if [ -z "$round" ]; then
      round="$("$PY" - "$RUN" <<'PYX'
import os, sys
base = os.path.join(sys.argv[1], "rounds")
labels = [d for d in (os.listdir(base) if os.path.isdir(base) else [])
          if d[:1].isdigit() and (
              os.path.exists(os.path.join(base, d, "verdict.json")) or
              os.path.exists(os.path.join(base, d, "compare-verdict.json"))
          )]
labels.sort(key=lambda s: (int(''.join(c for c in s if c.isdigit()) or 0), s))
print(labels[-1] if labels else "")
PYX
)"
    fi
    [ -n "$round" ] || { echo "hc html <round>   (no rounds yet: run hc start)" >&2; exit 2; }
    echo "building the review page for round $round"
    exec "$PY" "$script" compare-html "$RUN" "$round" "$@"
    ;;
  raw)
    exec "$PY" "$script" "$@"
    ;;
  *)
    # unknown verb: treat it as a hillclimb.py subcommand
    exec "$PY" "$script" "$verb" "$@"
    ;;
esac