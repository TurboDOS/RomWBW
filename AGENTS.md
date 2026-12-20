# AGENTS.md: working on TurboDOS for RomWBW

TurboDOS 1.43 (Z80) drivers for single-board computers that run RomWBW
(RC2014, SC126 and the rest). Every driver goes through RomWBW HBIOS calls,
so one set of modules works on every board. The network master WBWNET adds
the drives and printer of [tdfsd](https://github.com/TurboDOS/tdfsd), the
Linux TurboDOS file server, over a serial line (CKTWBW) or a W5500 Ethernet
chip on the SC126 (CKTW55). Read README.md, docs/simh-test.md and
docs/sc126-w5500.md before changing behaviour.

## Layout

| Path | What it is |
|---|---|
| `nitwbw.mac` | hardware init (HDWNIT); calls TIKNIT |
| `conwbw.mac` | console: HBIOS unit 80H (current console), patch `CONUNT` |
| `dskwbw.mac` | disks: HBIOS units, hd1k/hd512 slices via EXT_SLICE, ROM/RAM sizes via DIOCAP |
| `bnkwbw.mac` | bank-select driver for the banked systems (HBIOS banks, HB_BNKSEL) |
| `tikwbw.mac` | system tick from the HBIOS timer, clock from the HBIOS RTC |
| `cktwbw.mac` | circuit driver to tdfsd over an HBIOS serial unit (Z80 port of tdfsd `CKTSER.A`) |
| `cktw55.mac` | circuit driver to tdfsd over a W5500 on the Z180 CSIO, UDP (like tdfsd `CKTNE2.A`) |
| `somwbw.mac`, `debugwbw.mac` | sign-on message, debug output |
| `wbwload` | loader OSLOAD.COM |
| `wbwsgl` | single user, local disks only |
| `wbwnet`, `wbwbnk` | network master, non-banked and banked |
| `w55net`, `w55bnk` | the same for an SC126 with a W5500 (CKTW55) |
| `*.gen` / `*.par` | GEN module list and patch file for each system |
| `tools/sysmove.py` | makes a banked .SYS loadable by OSLOAD |
| `docs/simh/` | SIMH patch, RomWBW ROM config and SIMH script for testing |

## Build and test

There is no build script in this repository. The modules are assembled
with Microsoft M80 and linked with TurboDOS GEN, both Z80 programs, run on
Linux under emu2 with `TZ80.CMD` (see Related repositories). The Z80
distribution (RELs, M80, GEN, DREQUATE and the Z180 includes) is in
`/home/jrl/src/turbodos_z80` on John's machine, not here.

```
M80 =CKTWBW                   one per changed module
GEN WBWLOAD.COM               the loader
GEN WBWNET.SYS ;UF8D0         non-banked: no ;K
GEN WBWBNK.SYS ;K8000 ;UF8D0  banked, then on Linux:
python3 tools/sysmove.py WBWBNK.SYS OSMASTER.SYS
```

* `;UF8D0` keeps the system below DSKWBW's sector buffer (F8ED) and the
  HBIOS proxy (FE00). Never `;K` on a non-banked system: `;K8000` puts the
  image over OSLOAD.
* A banked system must go through `sysmove.py`, because its load address
  (1273) is inside OSLOAD itself.
* OSLOAD must not test or clear memory: keep `MEMTOP = (0)` in
  `wbwload.par` (John's rule).
* Testing: SIMH AltairZ80 for the Z80 (docs/simh-test.md, build the copy
  WBWTST with `CKTUNT = 0`), EmulatorKit `rcbus-z180 -m sc126` for the Z180
  and the W5500 (the lab's branch `lab-w5500`). SIMH has no Z180, so
  BNKWBW-on-Z180 and CKTW55 can only be tried in EmulatorKit. Nothing here
  has run on a real SC126 yet.
* In the lab, `./lab build z80` and `./lab build sc126` build every system
  from this repository and put them on the disk images.

## Rules and gotchas

* **Line endings.** `.mac`, `.gen` and `.par` files are CRLF, and must stay
  CRLF: the CP/M tools need them. Markdown and Python files are LF. Check
  with `file` after editing; most editors and tools here write LF.
* **M80 names are 6 characters.** Longer names are cut to 6 and can clash
  silently (`CONSTAT1` and `CONSTAT2` were both `CONSTA`). `NAME::` makes a
  public symbol. M80 has no local labels: every label is module-global,
  so the drivers prefix branch targets with a routine tag (`PL.T`, `SC.1`).
* **Instance names.** Driver entry points end in `@` (`CKTDR@`,
  `CKTIN@`), which GEN turns into the instance name `CKTDRA`; `.par` files
  refer to `CKTDRA`, `DSKDRA`.
* **Patch points** are public data set from the `.par` file: `CKTUNT`,
  `CKTCFG`, `PEERAD`, `HELNOD`, `RXSPIN` (CKTWBW), `W5MAC`, `W5IP`,
  `PEERIP` and so on (CKTW55), `BNKTPA`, `CONUNT`. Document a new one in the
  driver header and the README tables.
* **Keep CKTWBW and CKTW55 in step with each other and with tdfsd's
  8086 drivers** (CKTSER, CKTNE2, CKTVIO): frame logic, DATA/ACK with the ACK
  carried in DATA, HELLO, PING, timers. A protocol change goes into all of
  them and into tdfsd `src/link.c`.
* **Nodes (link protocol 3, tdfsd PR 8).** With `HELNOD = (0100)` the
  driver asks tdfsd for a node and stores it in its `CKTAST` entry
  (SETNOD); any other value is claimed and must match `CKTAST`. tdfsd sends
  UNREACH when another node goes, and the driver reports it as a crash of
  that node. See tdfsd docs/link-protocol.md, "Addressing".
* **One message slot.** CKTWBW holds one extra DATA unacknowledged while
  TurboDOS has not taken the last message; dropping it costs a 500 ms
  resend. Keep that behaviour.
* **HBIOS units.** Unit 0 can be the link (it is in SIMH), so console and
  debug output go to unit 80H, never unit 0. The link unit must not be the
  console. The HBIOS 50 Hz timer must run: CKTWBW and TIKWBW time from it.
* **Bank limits.** The OS's buffers share bank 0 with the OS below 1273
  (about 4K). Drivers may move data straight to a program only in bank 0 or
  common memory. Don't enlarge the RAM disk on a board that runs WBWBNK.
* **Single process.** WBWNET is built from STDMASTR, because DSPSGL runs
  only one process and the network needs more.
* Each driver keeps an edit history in its header (`MM/DD/YY jrl ...`)
  and a version date. Add a line when you change a driver.

## Conventions

* Commit messages: a subject line, then a short body on what changed and
  why. Name the module in the subject (`CKTWBW: ...`).
* Don't commit the TurboDOS distribution (.REL, .COM, M80, GEN, the
  DREQUATE includes) or built .SYS/.COM files.
* Update README.md (and docs/ when testing changes) when a module, a patch
  point or the build changes.

## Related repositories

All in the TurboDOS GitHub organisation:

| Repository | What it is |
|---|---|
| [tdfsd](https://github.com/TurboDOS/tdfsd) | Linux file server: node 0x0101, the link protocol, the 8086 drivers (CKTSER, CKTNE2, CKTVIO) and boot loaders |
| [RomWBW](https://github.com/TurboDOS/RomWBW) | Z80 TurboDOS 1.43 drivers for RomWBW boards (M80), incl. CKTWBW (serial) and CKTW55 (W5500) to tdfsd |
| [tpcnet](https://github.com/TurboDOS/tpcnet) | DOS clients of tdfsd over a packet driver: TPCRDR (INT 2Fh redirector) and TURBOPC.DRV |
| [emu2-cpm86-TurboDOS](https://github.com/TurboDOS/emu2-cpm86-TurboDOS) | CP/M-86 emulator with TurboDOS T-functions; runs TASM, TLINK, PACKAGE, and Z80 tools (M80, GEN) under TZ80.CMD |
| [TurboDOS86](https://github.com/TurboDOS/TurboDOS86) | TurboDOS 8086 1.43 OS module sources (.A), verified against the shipped .O files |

How they depend on each other:

* The link protocol lives in tdfsd `docs/link-protocol.md`. A change to it
  goes into `src/link.c`, the three 8086 drivers, CKTWBW and CKTW55 in
  RomWBW, and `src/link.inc` in tpcnet (which still speaks version 1).
* All TurboDOS system builds (8086 sysgen, Z80 M80/GEN) run under emu2 from
  emu2-cpm86-TurboDOS. Use a build from its default branch `local/cpm86`:
  older emus lack fixes the builds need (C-152 parse leaves DX at the end of
  the name, needed for GEN options under TZ80).
* The TurboDOS distribution itself (.O, .REL, .CMD, .COM, STDSLAVE.PKG) is
  not in any of these repositories and must not be committed: it is not ours
  to publish.

## The lab (John's machine)

`~/src/turbodos-lab` on nexus2 runs everything together: one tdfsd, three
8086 slaves in QEMU (serial, NE2000, virtio-net), three Z80 RomWBW masters
in SIMH, an SC126 (Z180, W5500) in EmulatorKit, and MS-DOS and FreeDOS PCs
with TPCRDR or TurboDOS/PC. Its README.md is the reference.

* `./lab up` / `./lab down` start and stop it, `./lab test` checks that
  every machine answers and sees the shared drive, `./lab status`,
  `./lab restart NAME`, `./lab log NAME`, `./lab build x86|z80|sc126|rom|tools`.
  Settings are in `lab.conf`; `./lab down; ./lab up` after a change.
* Its `tdfsd/`, `RomWBW/` and `emu2-cpm86-TurboDOS/` are clones of these
  repositories, and `./lab build` builds from them. tpcnet is in `~/src/tpcnet`.
* The lab machine cannot push to GitHub. Work done there comes back as a
  git bundle (plus a PR description) in the project files; a cloud session
  fetches the bundle, pushes the branch and opens the PR. Don't expect
  `git push` to work on nexus2.
* Consoles are telnet ports 2301-2303 (8086), 2311-2313 (Z80), 2321
  (SC126), 2331 (dos-1); fdos-1 is VNC only.
