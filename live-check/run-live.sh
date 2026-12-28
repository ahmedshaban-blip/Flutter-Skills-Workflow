#!/usr/bin/env bash
# Bring up a real Flutter endpoint and drive it with the fp from this branch.
# Every command's raw output, its character count and its elapsed time are
# printed and appended to live-check-output.log. A failure is the result:
# nothing here hides one.
set -u
ROOT=$(cd "$(dirname "$0")/.." && pwd)
APP="$ROOT/live-check/app"
FP="python3 $ROOT/flutter-pilot/scripts/flutter_pilot.py"
LOG="$ROOT/live-check-output.log"
LAST_OUT=""
LAST_RC=1
: > "$LOG"

say() { echo "=== $*" | tee -a "$LOG"; }

touch "$ROOT/live-test.log" "$ROOT/live-web.log" "$ROOT/live-pubget.log"

run() {                       # run <label> <command...>
  local label=$1; shift
  local out rc start end chars
  start=$(date +%s%3N)
  out=$("$@" 2>&1); rc=$?
  end=$(date +%s%3N)
  chars=${#out}
  {
    echo "--- $label | exit $rc | ${chars} chars | $((end - start)) ms"
    echo "    \$ $*"
    printf '%s\n' "$out" | sed 's/^/    /'
  } | tee -a "$LOG"
  LAST_OUT="$out"; LAST_RC=$rc
  return 0
}

wait_for_uri() {              # wait_for_uri <file> <tries>
  local file=$1 tries=${2:-60} i uri=""
  for i in $(seq 1 "$tries"); do
    grep -hE '(Dart VM|Debug service|is available at)' "$file" 2>/dev/null | tail -2 | sed 's/^/    service line: /' >> "$LOG"
    uri=$(grep -oE '(https?|wss?)://127\.0\.0\.1:[0-9]+/[A-Za-z0-9_=+%-]+/?(ws)?' "$file" 2>/dev/null | head -1)
    [ -n "$uri" ] && { printf '%s' "$uri"; return 0; }
    sleep 2
  done
  return 1
}

say "flutter: $(flutter --version 2>&1 | head -1)"
say "marionette: $(command -v marionette || echo MISSING)"

# ------------------------------------------------------------ endpoint hunt
# A URI on its own is not an endpoint: marionette also needs the app's
# ext.flutter.marionette extensions to answer. So each candidate is tried with
# a real `fp snap` before it is accepted, and every attempt is reported.
try_endpoint() {               # try_endpoint <label> <logfile> <pid> <uri>
  local label=$1 file=$2 pid=$3 uri=$4
  say "$label: URI $uri"
  run "$label: fp use" $FP use "$uri"
  run "$label: fp snap" $FP snap
  if [ "$LAST_RC" -eq 0 ]; then
    URI="$uri"
    return 0
  fi
  say "$label: the URI answers but fp snap failed; this endpoint cannot drive the app"
  kill "$pid" 2>/dev/null || true
  return 1
}

URI=""
TEST_PID=""; WEB_PID=""

say "endpoint 1: flutter test --start-paused"
(cd "$APP" && timeout 600 flutter test --start-paused test/live_test.dart \
   > "$ROOT/live-test.log" 2>&1) &
TEST_PID=$!
CAND=$(wait_for_uri "$ROOT/live-test.log" 60) || CAND=""
if [ -n "$CAND" ]; then
  try_endpoint "endpoint 1" "$ROOT/live-test.log" "$TEST_PID" "$CAND" || URI=""
else
  say "endpoint 1: no VM service URI appeared"
  tail -30 "$ROOT/live-test.log" | sed 's/^/    /' | tee -a "$LOG"
  kill "$TEST_PID" 2>/dev/null || true
fi

if [ -z "$URI" ]; then
  # `-d web-server` only waits: its debug service starts when a browser loads
  # the page. So drive Chrome, on a virtual display when there is no screen.
  WEB_ARGS="-d chrome --web-port 8080"
  WEB_CMD="flutter run $WEB_ARGS"
  if [ -z "${DISPLAY:-}" ]; then
    if command -v xvfb-run >/dev/null 2>&1; then
      WEB_CMD="xvfb-run -a flutter run $WEB_ARGS"
      say "endpoint 2: no DISPLAY, so chrome runs under xvfb-run"
    else
      WEB_CMD="flutter run -d web-server --web-port 8080"
      say "endpoint 2: no DISPLAY and no xvfb-run, falling back to web-server (which needs a browser to connect)"
    fi
  fi
  say "endpoint 2: $WEB_CMD"
  (cd "$APP" && timeout 600 $WEB_CMD > "$ROOT/live-web.log" 2>&1) &
  WEB_PID=$!
  CAND=$(wait_for_uri "$ROOT/live-web.log" 120) || CAND=""
  if [ -n "$CAND" ]; then
    try_endpoint "endpoint 2" "$ROOT/live-web.log" "$WEB_PID" "$CAND" || URI=""
  else
    say "endpoint 2: no VM service URI appeared"
    tail -40 "$ROOT/live-web.log" | sed 's/^/    /' | tee -a "$LOG"
  fi
fi

if [ -z "$URI" ]; then
  say "RESULT: no endpoint could drive the app. The raw logs above are the result."
  [ -n "$WEB_PID" ] && kill "$WEB_PID" 2>/dev/null
  exit 1
fi
say "driving $URI"

# -------------------------------------------------------------- drive it
say "driving $URI"
run "fp use"        $FP use "$URI"
run "fp snap"       $FP snap
run "fp find"       $FP find "First row"
run "tap by selector" $FP tap --key open_form
run "type by selector" $FP type --key email_field "a@b.io"
run "fp run two steps" $FP run "tap --key submit; key enter"
run "fp snap after run" $FP snap

say "record a flow with --success"
run "test init"   $FP test init "$APP" --patrol-source pub
(cd "$APP" && flutter pub get > "$ROOT/live-pubget.log" 2>&1)
# The app is on Done at this point, so the flow is: back to the form, submit.
# (An earlier version tapped open_form here, which is not on that screen; fp
# failed with 'Extension marionette.tap failed', correctly.)
run "record start" $FP test record login --success "Welcome, Ahmed"
run "back to the form" $FP back
run "record step: submit" $FP tap --key submit
run "record stop" $FP test stop
run "replay"      $FP test replay login --verbose
run "state"       $FP state

say "DONE"
