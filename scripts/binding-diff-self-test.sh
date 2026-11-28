#!/bin/sh
# Prove binding-diff accepts mouse-for-transparent edits and rejects other edits.

set -eu

root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
script="$root/scripts/binding-diff.py"
keymap="$root/config/adv360.keymap"
labels="$root/config/info.json"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

python3 "$script" "$keymap" "$keymap" --labels "$labels" >"$tmp/same.txt"
grep -q '^OK$' "$tmp/same.txt"
grep -q '^non-mouse changes: 0$' "$tmp/same.txt"

python3 - "$keymap" "$tmp/mouse.keymap" <<'PY'
import pathlib, sys
source, dest = sys.argv[1:]
text = pathlib.Path(source).read_text()
old = "&trans"
new = "&mkp LCLK"
if old not in text:
    raise SystemExit("fixture keymap has no &trans")
pathlib.Path(dest).write_text(text.replace(old, new, 1))
PY
python3 "$script" "$keymap" "$tmp/mouse.keymap" --labels "$labels" >"$tmp/mouse.txt"
grep -q '^OK$' "$tmp/mouse.txt"
grep -q '^mouse changes: 1$' "$tmp/mouse.txt"

python3 - "$keymap" "$tmp/bad.keymap" <<'PY'
import pathlib, sys
source, dest = sys.argv[1:]
text = pathlib.Path(source).read_text()
old = "&kp EQUAL"
new = "&kp N1"
if old not in text:
    raise SystemExit("fixture keymap has no &kp EQUAL")
pathlib.Path(dest).write_text(text.replace(old, new, 1))
PY
if python3 "$script" "$keymap" "$tmp/bad.keymap" --labels "$labels" >"$tmp/bad.txt"; then
    echo "self-test failed: a Base binding change was accepted" >&2
    exit 1
fi
grep -q '^FAIL$' "$tmp/bad.txt"
grep -q 'non-mouse changes: 1' "$tmp/bad.txt"

echo "binding-diff self-test OK"
