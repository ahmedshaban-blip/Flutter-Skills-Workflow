#!/usr/bin/env bash
# Put `hc` on PATH and (optionally) load the alias in your shell rc.
#   ./hc-install.sh                 install to ~/.local/bin
#   ./hc-install.sh --alias         also add `alias hc=...` to ~/.bashrc / ~/.zshrc
#   ./hc-install.sh --dir /usr/local/bin
set -euo pipefail

self="${BASH_SOURCE[0]}"
if [ -L "$self" ]; then self="$(readlink -f "$self" 2>/dev/null || echo "$self")"; fi
here="$(cd "$(dirname "$self")" && pwd)"

dest="$HOME/.local/bin"
want_alias=0
while [ $# -gt 0 ]; do
  case "$1" in
    --alias) want_alias=1 ;;
    --dir) dest="$2"; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

mkdir -p "$dest"
ln -sf "$here/hc" "$dest/hc"
chmod +x "$here/hc"
echo "installed: $dest/hc  ->  $here/hc"

case ":$PATH:" in
  *":$dest:"*) ;;
  *) echo "NOTE: $dest is not on your PATH. Add this to your shell rc:"
     echo "      export PATH=\"$dest:\$PATH\"" ;;
esac

if [ "$want_alias" = 1 ]; then
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    [ -e "$rc" ] || continue
    if grep -q "alias hc=" "$rc" 2>/dev/null; then
      echo "alias already in $(basename "$rc")"
    else
      printf '\n# flutter-hillclimb\nalias hc="%s/hc"\n' "$here" >> "$rc"
      echo "alias added to $(basename "$rc")  (open a new shell or: source $rc)"
    fi
  done
fi

# Pillow is what makes scroll capture exact (seamless 0px-overlap pages). Everything else runs without it.
PY=""
if command -v python3 >/dev/null 2>&1; then PY=python3
elif command -v python >/dev/null 2>&1; then PY=python
fi
if [ -n "$PY" ]; then
  if "$PY" -c 'import PIL' >/dev/null 2>&1; then
    echo "Pillow: installed ($("$PY" -c 'import PIL; print(getattr(PIL, "__version__", "unknown"))')) - exact 0px-overlap scroll capture is on"
  else
    echo "Pillow: NOT installed - scroll capture will be APPROXIMATE (pages may overlap or leave a gap)."
    echo "        exact 0px-overlap pages need it:  $PY -m pip install Pillow"
  fi
fi

echo
echo "try:  hc --help"
