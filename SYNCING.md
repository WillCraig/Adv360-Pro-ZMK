# Syncing this fork with Kinesis V3.0

`upstream` is [KinesisCorporation/Adv360-Pro-ZMK](https://github.com/KinesisCorporation/Adv360-Pro-ZMK), branch `V3.0`. That remote is fetch-only. Do not push to it, and do not open issues or pull requests there. Do not push to [ReFil/zmk](https://github.com/ReFil/zmk) either. Firmware feedback for the Kinesis fork belongs on the Kinesis repository; this fork's issues are for Will's keymap.

## Update the fork's V3.0

```sh
git fetch upstream
git checkout V3.0
git merge upstream/V3.0
git push origin V3.0
```

## Rebase a feature branch

```sh
git fetch upstream
git checkout <branch>
git rebase upstream/V3.0
```

Mouse emulation commits only change `config/adv360.keymap` and `config/keymap.json`. Everything else added for this work is new (`tests/`, `scripts/`, `docs/`, `.github/workflows/mouse-emulation.yml`). `config/west.yml`, the board files, the defconfigs, the Makefile, and `.github/workflows/build.yml` are left alone so Kinesis updates can merge without touching the build.

If `adv360.keymap` conflicts, keep upstream's binding for every key that is not a mouse behavior (`&mmv`, `&msc`, `&mkp`) and put the mouse keys back on Fn positions that are still `&trans`. Then check:

```sh
git show upstream/V3.0:config/adv360.keymap > /tmp/upstream.keymap
python3 scripts/binding-diff.py /tmp/upstream.keymap config/adv360.keymap --labels config/info.json
```

The script must print `non-mouse changes: 0` and `OK`. Update the matching Fn strings in `config/keymap.json` so the keymap editor stays aligned, and re-run `scripts/binding-diff-self-test.sh`.
