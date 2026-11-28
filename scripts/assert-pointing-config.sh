#!/bin/sh
# Confirm a ZMK build .config enabled pointing support.
# Usage: assert-pointing-config.sh path/to/.config

set -eu

file=${1:?usage: assert-pointing-config.sh path/to/.config}

if [ ! -f "$file" ]; then
    echo "missing config: $file" >&2
    exit 1
fi

if grep -q '^# CONFIG_ZMK_POINTING is not set$' "$file"; then
    echo "CONFIG_ZMK_POINTING is not set in $file" >&2
    exit 1
fi

if ! grep -qx 'CONFIG_ZMK_POINTING=y' "$file"; then
    echo "CONFIG_ZMK_POINTING=y not found in $file" >&2
    exit 1
fi

echo "CONFIG_ZMK_POINTING=y confirmed in $file"
