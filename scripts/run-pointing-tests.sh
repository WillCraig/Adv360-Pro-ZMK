#!/bin/sh
# Run tests/pointing with ReFil adv360-z3.5-2's run-test.sh.
#
# ADV360_WEST_WORKSPACE must be a west workspace (west init -l config && west update)
# for this repo. The container image is zmkfirmware/zmk-build-arm:3.5, which still
# builds the native_posix_64 runner used by that ZMK revision.

set -eu

root=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
workspace=${ADV360_WEST_WORKSPACE:?Set ADV360_WEST_WORKSPACE to a west workspace}

if [ ! -x "$workspace/zmk/app/run-test.sh" ]; then
    echo "missing $workspace/zmk/app/run-test.sh (west update has not finished)" >&2
    exit 1
fi

repo_mount="$root:/repo"
if [ -z "${ZMK_TESTS_AUTO_ACCEPT:-}" ]; then
    repo_mount="$root:/repo:ro"
fi

docker run --rm \
    -v "$workspace":/work \
    -v "$repo_mount" \
    -w /work \
    -e ZMK_TESTS_AUTO_ACCEPT="${ZMK_TESTS_AUTO_ACCEPT:-}" \
    -e J="${J:-2}" \
    zmkfirmware/zmk-build-arm:3.5 \
    sh -c 'set -eu
        west zephyr-export
        ZMK_SRC_DIR=/work/zmk/app
        ZMK_BUILD_DIR=/work/build-tests
        export ZMK_SRC_DIR ZMK_BUILD_DIR ZMK_TESTS_AUTO_ACCEPT J
        /work/zmk/app/run-test.sh /repo/tests/pointing'
