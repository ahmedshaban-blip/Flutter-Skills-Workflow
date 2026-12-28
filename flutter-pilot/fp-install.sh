#!/usr/bin/env sh
# Put `fp` on your PATH and, optionally, install the skill for an agent.
#
#   ./fp-install.sh                     symlink fp into ~/.local/bin
#   ./fp-install.sh --antigravity       copy the skill to ~/.gemini/config/skills
#   ./fp-install.sh --claude            copy the skill to ~/.claude/skills
#   ./fp-install.sh --project DIR       copy the skill to DIR/.agents/skills
#   ./fp-install.sh --check             report what is missing
#
# The skill is copied together with packages/pilot_flutter, so `fp setup-app`
# keeps working after the copy. Nothing needs root.
set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
NAME=flutter-pilot
PY=${FP_PYTHON:-python3}
BIN=${FP_BIN:-$HOME/.local/bin}
PKG=$(CDPATH= cd -- "$DIR/packages" 2>/dev/null && pwd || true)

say() { printf '%s\n' "$*"; }

check() {
  ok=0
  if command -v "$PY" >/dev/null 2>&1; then
    say "python: $($PY -V 2>&1)"
  else
    say "python: MISSING (install python3, or set FP_PYTHON)"; ok=1
  fi
  if command -v marionette >/dev/null 2>&1; then
    say "marionette: $(command -v marionette)"
  else
    say "marionette: MISSING (dart pub global activate marionette_cli)"; ok=1
  fi
  if command -v dart >/dev/null 2>&1; then
    say "dart: $(command -v dart)"
  else
    say "dart: MISSING (needed only to install marionette_cli)"
  fi
  if [ -d "$DIR/packages/pilot_flutter/lib" ]; then
    say "pilot_flutter: $DIR/packages/pilot_flutter"
  else
    say "pilot_flutter: MISSING (needed by fp setup-app)"; ok=1
  fi
  if command -v fp >/dev/null 2>&1; then
    say "fp: $(command -v fp)"
  else
    say "fp: not on PATH yet (run ./fp-install.sh)"
  fi
  return $ok
}

copy_skill() {
  target=$1
  mkdir -p "$target"
  dest="$target/$NAME"
  if [ -e "$dest" ]; then
    say "replacing $dest"
    rm -rf "$dest"
  fi
  mkdir -p "$dest"
  cp -R "$DIR/SKILL.md" "$DIR/README.md" "$DIR/references" "$DIR/assets" \
        "$DIR/scripts" "$DIR/test" "$DIR/fp" "$DIR/fp.cmd" "$DIR/fp-install.sh" \
        "$DIR/README.ar.md" "$DIR/START-HERE.ar.md" \
        "$DIR/INSTALL-ANTIGRAVITY.ar.md" "$dest/"
  if [ -n "$PKG" ] && [ -d "$PKG/pilot_flutter/lib" ]; then
    mkdir -p "$dest/packages"
    cp -R "$PKG/pilot_flutter" "$dest/packages/"
    say "installed package: $dest/packages/pilot_flutter"
  fi
  say "installed skill: $dest"
}

link_fp() {
  from=${1:-$DIR}
  mkdir -p "$BIN"
  ln -sf "$from/fp" "$BIN/fp"
  say "linked: $BIN/fp -> $from/fp"
  case ":$PATH:" in
    *":$BIN:"*) ;;
    *) say "add it to your PATH:  export PATH=\"$BIN:\$PATH\"" ;;
  esac
}

[ $# -eq 0 ] && { link_fp; check || true; exit 0; }

while [ $# -gt 0 ]; do
  case $1 in
    --antigravity) copy_skill "$HOME/.gemini/config/skills"
                   link_fp "$HOME/.gemini/config/skills/$NAME" ;;
    --claude)      copy_skill "$HOME/.claude/skills"
                   link_fp "$HOME/.claude/skills/$NAME" ;;
    --project)     [ $# -ge 2 ] || { say "--project needs a directory"; exit 2; }
                   copy_skill "$2/.agents/skills"
                   link_fp "$2/.agents/skills/$NAME"
                   shift ;;
    --check)       check ;;
    -h|--help)     sed -n '2,12p' "$0" ;;
    *)             say "unknown option: $1"; exit 2 ;;
  esac
  shift
done
