#!/usr/bin/env bash
# General web-hillclimb wrapper. Kept as a separate helper filename for parity with the source package.
set -euo pipefail
self="${BASH_SOURCE[0]}"
if [ -L "$self" ]; then self="$(readlink -f "$self" 2>/dev/null || echo "$self")"; fi
here="$(cd "$(dirname "$self")" && pwd)"
script="$here/scripts/hillclimb.py"
[ -f "$script" ] || { echo "hc: cannot find scripts/hillclimb.py next to $here" >&2; exit 2; }
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
else echo "hc: Python 3 is not on PATH" >&2; exit 2; fi
export HILLCLIMB_BIN=hc
state=".web-hillclimb/.current"
RUN=".web-hillclimb/ui"
[ -f "$state" ] && RUN="$(cat "$state")"
if [ "${1:-}" = "use" ]; then
  [ $# -ge 2 ] || { echo "hc use <run-dir>" >&2; exit 2; }
  mkdir -p .web-hillclimb; printf '%s\n' "$2" > "$state"; echo "run dir: $2"; exit 0
fi
case "${1:-}" in
  start|finish|next|status|logs|settle)
    verb="$1"; shift; exec "$PY" "$script" "$verb" "$RUN" "$@" ;;
  html)
    shift; round="${1:-}"; if [ -n "$round" ] && [[ "$round" != --* ]]; then shift; else round=""; fi
    [ -n "$round" ] || { echo "usage: hc html <round> [--embed] [--open]" >&2; exit 2; }
    exec "$PY" "$script" compare-html "$RUN" "$round" "$@" ;;
  raw) shift; exec "$PY" "$script" "$@" ;;
  ""|-h|--help|help)
    echo 'hc start --url http://localhost:3000 --screen "Home" --criteria "hierarchy,responsive,readability"'
    echo 'hc start | hc finish <round> <reply> | hc finish <round> --compare <reply>'
    echo 'hc next | hc status | hc logs | hc html <round> | hc use <run-dir>' ;;
  *) verb="$1"; shift; exec "$PY" "$script" "$verb" "$@" ;;
esac
