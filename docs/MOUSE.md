# Advantage 360 Pro mouse keys

Mouse keys live on the Fn layer, on positions that were `&trans`. Base, Keypad, and Mod are unchanged. Reserved extra layers are unchanged.

Hold the **left Fn key** (bottom-left key, the same key that already turns Fn on). The right hand is then a mouse. The right Fn key still turns the same layer on, but it sits under the mouse hand.

```
Fn layer, right hand (blank cells are still transparent):

 +--------------+--------------+--------------+--------------+--------------+
 | Y            | U            | I            | O            | P            |
 | scroll left  |              | move up      | scroll right |              |
 +--------------+--------------+--------------+--------------+--------------+
 | H            | J            | K            | L            | ;            |
 | back (MB4)   | move left    | move down    | move right   | forward (MB5)|
 +--------------+--------------+--------------+--------------+--------------+

Thumbs, while Fn is held:

  PgUp          middle click
  Enter         right click
  Space         left click
  Up            scroll up
  Down          scroll down
```

| Behavior | Keys | HID |
| --- | --- | --- |
| `&mmv` | I J K L | cursor |
| `&msc MOVE_X/Y(±64)` | Y, O, Up, Down | scroll |
| `&mkp LCLK` / `RCLK` / `MCLK` | Space, Enter, PgUp | buttons 1, 2, 3 |
| `&mkp MB4` / `MB5` | H, ; | buttons 4 and 5 (back / forward) |

Cursor speed is the `&mmv` default from ReFil `adv360-z3.5-2` (value 600, 300 ms ramp). Scroll does not use the `SCRL_*` macros. Those encode a speed of 10, and this behavior emits `speed * 16 ms / 1000` per tick, keeping a fractional remainder. Speed 10 therefore clicks about once every 100 ms (about 10 steps per second). `MOVE_X/Y(±64)` is one step on every 16 ms tick, about 60 steps per second while the key is held. Lower the 64 in `config/adv360.keymap` if that is too fast; the binding diff still accepts it as a mouse binding.

`CONFIG_ZMK_POINTING=y` is already set in `config/boards/arm/adv360/adv360_left_defconfig`. The left half is the split central and owns the HID reports. This branch does not edit that defconfig. `scripts/assert-pointing-config.sh` checks the generated left `.config` after a build.

## What not to flash until this is reviewed

Do not copy a UF2 from this branch onto the keyboard until you have read the rollback section and decided the keymap is the one you want. Builds in CI and in Docker are the proof. Flashing is a separate step.

## Safe flashing

Use a **pair** of UF2s from the same build: both halves, and the same variant.

- `firmware-no-clique` is the plain ZMK build (`build.yml` job "Build (Legacy)").
- `firmware-clique` builds the **left** half with `-DCONFIG_ZMK_STUDIO=y` and the `studio-rpc-usb-uart` snippet. That is the firmware Clique talks to. The right half of that job is still a normal build.

Do not mix a no-clique left UF2 with a Clique-saved keymap, and do not mix left and right files from different commits.

Bootloader entry that does not depend on the keymap: the physical reset buttons. The [README](../README.md) points at section 2.7 of the Advantage 360 Pro user manual. The Mod-layer `&bootloader` keys are the usual path only when Mod still works.

Copy the UF2 to the drive that appears. Flash the left half, power-cycle both halves, then flash the right half, as the README describes. Some operating systems report a spurious eject error after the copy. That matches the note in the README and does not by itself mean the write failed.

### Clique and custom UF2s

Clique stores keymap edits in on-keyboard settings. A later custom UF2 does not automatically erase them. [KinesisCorporation/Adv360-Pro-ZMK#825](https://github.com/KinesisCorporation/Adv360-Pro-ZMK/issues/825) is an open report of that: `settings-reset.uf2` was not enough, Mod stayed dead, and Clique's **Restore Default Keymap** (while Clique firmware was still installed) cleared it.

If this keyboard has ever been edited in Clique:

1. Boot the left half to the drive and copy [`settings-reset.uf2`](../settings-reset.uf2) from this repo.
2. Flash the Clique (studio) firmware again if it is no longer installed, open Clique, and choose Restore Default Keymap.
3. Then flash the UF2 pair you actually want, both halves, from the same build.

If you only use GitHub UF2s and have never opened Clique, step 2 does not apply. Still flash `settings-reset.uf2` when moving between a factory image and a custom one, or when BLE bonds need to be dropped.

## Rollback

1. Enter the bootloader with the physical reset button (Mod may be unusable if a Clique override is stuck).
2. Copy `settings-reset.uf2` to the left half.
3. If Clique was in use, restore its default keymap before leaving Clique firmware. See issue 825 above.
4. Flash a known-good pair:
   - the `V3.0` GitHub Actions artifacts (`firmware-no-clique` or `firmware-clique`), or
   - the factory package from [Kinesis firmware updates](https://kinesis-ergo.com/support/kb360pro/#firmware-updates).
5. Flash left, power-cycle, flash right.

## BLE re-pair

The stock V3.0 left defconfig already sets `CONFIG_ZMK_POINTING=y`, so a keymap-only build of this branch does not add pointing to the Kconfig. Hosts that paired to current V3.0 firmware already have a descriptor that includes a mouse. Re-pair anyway if the computer still has a bond from older firmware that did not advertise a mouse: many stacks cache the HID report descriptor until the bond is deleted, and a stale descriptor drops the new reports.

1. Remove the keyboard from the computer's Bluetooth device list.
2. Clear the keyboard's bond for that profile. On the stock Mod layer, `&bt BT_CLR` is the left-GUI thumb key (`LGui` in `config/info.json`). Hold Mod and tap that key.
3. Pair again.

Confirm the generated config still contains the flag:

```sh
scripts/assert-pointing-config.sh build/left/zephyr/.config
```

## Checks

| Check | Where |
| --- | --- |
| Both halves, clique and no-clique, `zmkfirmware/zmk-build-arm:stable` | `.github/workflows/build.yml` (unchanged) and a local Docker run of the same west commands |
| `CONFIG_ZMK_POINTING=y` in the left `.config` | `scripts/assert-pointing-config.sh`, job `pointing-config` |
| Keymap still parses | `keymap-drawer` 0.23.0 against `config/adv360.keymap` and `config/info.json` |
| No non-mouse binding edits | `scripts/binding-diff.py` |
| Move, click, scroll, momentary layer | `tests/pointing/`, `zmk-build-arm:3.5`, `native_posix_64` |

`.github/workflows/mouse-emulation.yml` runs the drawer, the binding diff, the left pointing assert, and the behavior tests. It triggers on `pull_request` and `workflow_dispatch` only.
