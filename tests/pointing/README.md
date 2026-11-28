# Pointing behavior tests

Small `native_posix_64` keymaps for the ReFil ZMK revision this config builds
(`adv360-z3.5-2`). They are adapted from `app/tests/pointing/mkp` and
`app/tests/pointing/mouse-move` in that revision, plus scroll, back/forward
clicks, and a momentary-layer case.

Run them with that revision's `app/run-test.sh` inside
`zmkfirmware/zmk-build-arm:3.5`. This Zephyr line still uses the
`native_posix_64` board. Do not point these cases at upstream ZMK `main`
`native_sim` tests.

```sh
# From a west workspace that already ran `west init -l config` and `west update`
# against this repo (the firmware build workspace is fine):
ADV360_WEST_WORKSPACE=/path/to/west-workspace scripts/run-pointing-tests.sh
```

`run-test.sh` builds each directory that contains `native_posix_64.keymap`,
runs `zephyr/zmk.exe`, and diffs the filtered log against
`keycode_events.snapshot`.
