#!/usr/bin/env bash
# Put `fspec` on PATH.
#   ./fspec-install.sh                 install to ~/.local/bin
#   ./fspec-install.sh --dir /usr/local/bin
set -euo pipefail

self="${BASH_SOURCE[0]}"
if [ -L "$self" ]; then self="$(readlink -f "$self" 2>/dev/null || echo "$self")"; fi
here="$(cd "$(dirname "$self")" && pwd)"

dest="$HOME/.local/bin"
while [ $# -gt 0 ]; do
  case "$1" in
    --dir) dest="$2"; shift ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

mkdir -p "$dest"
ln -sf "$here/fspec" "$dest/fspec"
chmod +x "$here/fspec"
echo "installed: $dest/fspec  ->  $here/fspec"

case ":$PATH:" in
  *":$dest:"*) ;;
  *) echo "NOTE: $dest is not on your PATH. Add this to your shell rc:"
     echo "      export PATH=\"$dest:\$PATH\"" ;;
esac

command -v python3 >/dev/null 2>&1 || echo "NOTE: python3 is required."
python3 -c "import PIL" 2>/dev/null || echo "NOTE: Pillow is optional; install it only to measure screenshots (python3 -m pip install Pillow)."
