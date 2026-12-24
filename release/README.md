# Release image: standalone Z80 TurboDOS

`mkz80.sh` makes a bootable disk with TurboDOS for RomWBW, every source and DO
files that rebuild all of it on the disk. It needs no tdfsd. It runs in SIMH
AltairZ80; on a real board it has not been tried.

```sh
sudo apt install python3-pexpect       # only for the test
ROM=SBC_simh.rom release/mkz80.sh OUTDIR
release/imgtest.py OUTDIR/turbodos-z80 path/to/altairz80
```

The script takes these from the environment:

| Variable | What | Default |
|---|---|---|
| `Z80SRC` | clone of [TurboDOS_Z80](https://github.com/TurboDOS/TurboDOS_Z80) | `~/src/TurboDOS_Z80` |
| `DISTZ80` | the Z80 distribution: `.COM` files and `drequate.mac`, `serial.mac`, `z180*.mac` | `~/src/turbodos_z80` |
| `EMU`, `TZ80` | emu2 and `TZ80.CMD` | the lab's, `~/src/turbodos86` |
| `ROM` | RomWBW ROM for the SIMH SBC, copied next to the image | none |

[`z80/README.TXT`](z80/README.TXT) goes with the image and says how to start
it, what is on each drive and how to rebuild. In short: `B:`, `3:`,
`DO REBUILD`, `DO INSTALL`, then start again.

## Files

| File | What it is |
|---|---|
| `mkz80.sh` | the image, or with `kit` only its user areas (for the PC image, `release/mkpcsmp.sh` in TurboDOS86) |
| `hd1k.py` | RomWBW hd1k slices with files in user areas, and boot tracks |
| `imgtest.py` | deletes all objects and systems on the image, rebuilds and installs them in SIMH, starts again, compares |
| `z80/WBWSA.*`, `WBWSAB.*`, `WBWSALD.*` | the standalone systems (non-banked, banked) and their loader |
| `z80/SYSMOVE.MAC` | `tools/sysmove.py` as a TurboDOS command |
| `z80/WBWBOOT.MAC` | writes OSLOAD to the boot tracks of a slice, so that RomWBW starts TurboDOS without CP/M |
| `z80/*.DO`, `z80/STD*.PKG` | DO files and package lists. `BUILDOS.DO` is made by the script from the modules that exist |

`mkz80.sh` builds everything by running the commands of the DO files under
emu2, so the DO files are tested with every image.

## 1.43 and 1.44

The texts on the image are those of 1.44. `pkg/` and `cmds/` of TurboDOS_Z80
are used when they exist. The `.par` files have patch 1.43-01 commented out,
because `FILMGR.MAC` of 1.44 has that fix; the script also leaves it out when a
`.par` file still has it.

The released image is `images/turbodos-1.44-z80-simh.zip` in TurboDOS_Z80.
