#!/usr/bin/env bash
# Install the hc wrapper on PATH.
#   ./hc-install.sh                 install to ~/.local/bin
#   ./hc-install.sh --alias         also add alias to ~/.bashrc / ~/.zshrc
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
    --dir) [ $# -ge 2 ] || { echo "--dir requires a path" >&2; exit 2; }; dest="$2"; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done
mkdir -p "$dest"
ln -sf "$here/hc" "$dest/hc"
chmod +x "$here/hc"
echo "installed: $dest/hc -> $here/hc"
case ":$PATH:" in *":$dest:"*) ;; *) echo "NOTE: add to PATH: export PATH=\"$dest:\$PATH\"" ;; esac
if [ "$want_alias" = 1 ]; then
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    [ -e "$rc" ] || continue
    if grep -q 'alias hc=' "$rc" 2>/dev/null; then echo "alias already in $(basename "$rc")"
    else printf '\n# web-hillclimb\nalias hc="%s/hc"\n' "$here" >> "$rc"; echo "alias added to $(basename "$rc")"; fi
  done
fi
echo "try: hc --help"
