# RomWBW
Distribution of TurboDOS for RomWBW based SBCs

TurboDOS 1.43 and 1.44 (Z80) drivers for single-board computers that run
[RomWBW](https://github.com/wwarthen/RomWBW): RC2014, SC126 and the other
boards it supports. The drivers do all their I/O through RomWBW HBIOS
calls, so one set of modules works on every RomWBW board.

## Release 1.44

TurboDOS 1.44 for RomWBW is ready to run as a bootable disk for the SIMH
simulator, with every source and command files that rebuild it on the disk:
[turbodos-1.44-z80-simh.zip](https://github.com/TurboDOS/TurboDOS_Z80/blob/main/images/turbodos-1.44-z80-simh.zip)
in [TurboDOS_Z80](https://github.com/TurboDOS/TurboDOS_Z80). `README.TXT` in
it says how to start. How the disk is made: [release/README.md](release/README.md).

The drivers here ran on a real SC126 in December 2026 with TurboDOS 1.43,
banked and non-banked, with local disks and Ethernet. 1.44 has run in SIMH only.

With the 1.44 modules, take patch 1.43-01 (`OPNFIL+3D` and `PATCH`) out of the
`.par` files here; `release/mkz80.sh` does that. The `.REL` files of 1986 still
need it.

## Files

| File | What it is |
|---|---|
| `nitwbw.mac` | Hardware initialisation (HDWNIT) |
| `conwbw.mac` | Console driver: the HBIOS console unit |
| `dskwbw.mac` | Disk driver: HBIOS disk units |
| `bnkwbw.mac` | Bank-select driver (SELBNK, BNKNIT) for a banked system: HBIOS banks |
| `somwbw.mac` | Sign-on message area |
| `debugwbw.mac` | Debug output routines (DEBUGM, DEBUGH, ...) |
| `tikwbw.mac` | System tick from the HBIOS timer, clock set from the HBIOS RTC |
| `cktwbw.mac` | Network circuit driver to tdfsd over an HBIOS serial unit |
| `cktw55.mac` | Network circuit driver to tdfsd over Ethernet: a WIZnet W5500 on a Z180's CSIO (SC126) |
| `wbwload.gen/.par` | Loader OSLOAD |
| `wbwsgl.gen/.par` | Single-user system, local disks only |
| `wbwnet.gen/.par` | Network master: local disks plus the drives of tdfsd |
| `wbwbnk.gen/.par` | The same network master, banked: about 61K TPA instead of 31K |
| `w55net.gen/.par`, `w55bnk.gen/.par` | WBWNET and WBWBNK for an SC126 with a W5500: CKTW55 instead of CKTWBW |
| `tools/sysmove.py` | Makes a banked .SYS file loadable by OSLOAD, see below |
| `release/` | Standalone release image: boots by itself, holds all sources and rebuilds itself ([README](release/README.md)) |
| `docs/sc126-w5500.md` | Phase 2: a W5500 Ethernet module on the SC126 (CKTW55) |
| `docs/simh-test.md`, `docs/simh/` | Running WBWNET against tdfsd in SIMH AltairZ80 |

The modules are assembled with Microsoft M80 and linked with the TurboDOS
GEN command, for example:

```
M80 =CKTWBW
M80 =TIKWBW
GEN WBWLOAD.COM
GEN WBWNET.SYS ;UF8D0
```

`;UF8D0` keeps the system below F8D0. DSKWBW uses F8ED-FAEC as its sector
buffer and the HBIOS proxy sits at FE00. WBWNET has no bank manager, so it
is built without `;K`. Copy the .SYS file to OSMASTER.SYS for OSLOAD. The
banked system, WBWBNK, is built differently: see "Banked memory".

## Banked memory (WBWBNK)

WBWBNK is WBWNET with the TurboDOS bank manager. The OS moves into its own
32K bank and a program gets nearly all of the 64K address space:

| | WBWNET | WBWBNK |
|---|---|---|
| Top of the TPA (address in 0006) | 7DF7 | F4FD |
| `BUFFERS` "Memory Available" | 31,991 | 62,461 |

These figures are from the lab systems (SIMH and the SC126 in
EmulatorKit), which have the same modules as WBWNET. MBASIC starts with
37,167 bytes free on WBWBNK.

### How it is laid out

BNKWBW uses the banks that RomWBW's own banked CP/M 3 uses, and switches
them the same way, through the HBIOS proxy entry HB_BNKSEL (FFF3):

| TurboDOS | HBIOS bank | Holds |
|---|---|---|
| bank 0 | the bank OSLOAD runs in, BID_USR (normally 8E) | the OS, 1273-7FFF, and its disk buffers below that |
| bank 1 | BID_USR - 1, BID_AUX (normally 8D) | the TPA, 0100-7FFF |
| common | 8000-FFFF, not switched | the rest of the TPA up to F4FF, then the ?BANK? and ?PAGE? parts of the OS up to F8D0, DSKWBW's buffer, the HBIOS proxy |

RomWBW switches only the low 32K, so the system is generated with
`;K8000`. At start-up BNKNIT reads the banks from HBIOS (SYSGET BNKINFO),
checks that bank 1 is above the HBIOS bank, and copies page zero (the
RST 08 and interrupt vectors) from bank 0 into bank 1 with HB_BNKCPY, as
CP/M 3 does. It prints `Banked: OS bank 8E H, TPA bank 8D H`. The patch
point `BNKTPA` picks another HBIOS bank for the TPA (0 = BID_USR - 1). The
banks below BID_AUX are RAM disk banks, so don't make the RAM disk bigger
than the default on a board that runs WBWBNK.

SELBNK keeps every register but A, and the flags. The HBIOS entries it uses
(FFE0 HB_CURBNK, FFE4/FFE7 the copy banks, FFF0/FFF3/FFF6) are at the same
addresses from RomWBW 2.9.0 through the current 3.7 development builds.
HB_BNKSEL is only OUT instructions, so a bank switch doesn't go through
the HBIOS dispatcher.

### Building it

```
M80 =BNKWBW
GEN WBWBNK.SYS ;K8000 ;UF8D0
```

on a Linux machine:

```
python3 tools/sysmove.py WBWBNK.SYS OSMASTER.SYS
```

The module list differs from WBWNET in three places: BNKMGR in place of
FASLOD (BNKMGR has the banked local loader), BNKREQ in place of NETLOD (the
banked NETLOD, NETRDF and NETWRF), and BNKWBW.

**Why sysmove.py.** A .SYS file starts with its load address and length,
and OSLOAD reads the image to that address and jumps to it. The banked OS
starts at 1273, which is inside OSLOAD itself (0100-2E00), so OSLOAD would
overwrite itself as it read the file. sysmove.py puts the image just above
its own end (8400-F56C) behind a 14-byte stub that moves it down to 1273 and
jumps there. OSLOAD is unchanged, and it still doesn't test or clear
memory.

You can keep the non-banked system next to it: copy WBWNET.SYS to, for
example, OSNONBNK.SYS and boot it with `OSLOAD OSNONBNK.SYS`.

### Limits

* The OS's disk buffers and other dynamic memory share bank 0 with the OS,
  below 1273: about 4K. NMBUFS 4 with BUFSIZ 2 fits.
* Drivers that move data straight to a program's buffer must only do so in
  bank 0 or common memory (TurboDOS implementor's guide, "Bank-Select
  Driver"). DSKWBW goes through its buffer at F8ED, so it is fine.
* Any interrupt handler has to work whichever bank is selected. With
  RomWBW the HBIOS handles the interrupts: in IM1 through the vector in page
  zero, which BNKNIT copies into bank 1, and in IM2 (Z180) through vectors
  in common memory.

## Using tdfsd drives (WBWNET)

[tdfsd](https://github.com/TurboDOS/tdfsd) is a Linux file server that
acts as a second TurboDOS master and serves Linux directories as TurboDOS
drives and printers. WBWNET is a TurboDOS network master built from
STDMASTR. It keeps the local HBIOS disks and adds the drives and the
printer of tdfsd, reached over a serial line:

| Drive | Is |
|---|---|
| A: to E: | HBIOS disk units 0 to 4, as in WBWSGL |
| F: to O: | tdfsd drives A: to J: |
| P: | not used |

Printer A is tdfsd's printer A. The machine is network address 0100, tdfsd
is 0101. These are set in `wbwnet.par`.

### The serial line

CKTWBW sends the tdfsd link protocol (version 2, see tdfsd's
`docs/link-protocol.md`) over one HBIOS character unit. That unit can be
any RomWBW serial device, such as the second SIO or ACIA port of an RC2014
or the second ASCI port of an SC126, and it must not be the console. Set
these in `wbwnet.par`:

| Patch | Default | Meaning |
|---|---|---|
| `CKTUNT` | 1 | HBIOS character unit of the link |
| `CKTCFG` | (3983) | HBIOS line setting sent with CIOINIT at start-up: 115200 baud, 8N1, DTR and RTS. (0000) leaves the unit as RomWBW set it up |
| `PEERAD` | (0101) | Network address of tdfsd |
| `HELNOD` | (0100) | Our own address, the same as in CKTAST |
| `RXSPIN` | 20 | Status checks CKTWBW makes for the next byte of a frame before it gives up the poll. This only matters for a polled UART without a FIFO |

When TurboDOS has not yet taken the last message, CKTWBW holds one more
DATA frame without acknowledging it, and acknowledges it when the slot
frees. tdfsd waits for each ACK before it sends again, so one is enough.
Before this, such a frame was dropped and tdfsd sent it again after 500
ms, which on the SC126 happened to about every second frame of a file
transfer. A 11 KB COPY from tdfsd now takes 10 seconds instead of 19.

The board needs a running HBIOS system timer (50 Hz), which CKTWBW and
TIKWBW use for timing. RomWBW starts it on most boards. You can check it
with the RomWBW `TIMER` command.

On the Linux side, connect the serial line and give it to tdfsd:

```
tty = /dev/ttyUSB0 115200
```

### Changes for the network system

* **TIKWBW** gives TurboDOS a system tick. A poll routine reads the HBIOS
  timer, calls DLYTIC for every tick and RTCSEC once a second. This makes
  DELAY work and keeps the TurboDOS clock running, which a networked system
  needs. At start-up it also sets the TurboDOS date and time from the
  HBIOS RTC.
* **CONWBW** now dispatches (DELAY 0) while it waits for a key. Before
  this change it spun inside the driver, which stopped every poll routine,
  including the network one, while the prompt waited for input.
* RTCNUL stays in the system for its other routines. It also calls DLYTIC
  once every 256 dispatches as a stand-in tick, so DELAY runs about 1%
  short when TIKWBW is present. Nothing in these drivers depends on DELAY
  being exact.
* **CONWBW** and **DEBUGWBW** write to HBIOS unit 80H, which is the current
  console, instead of unit 0. Unit 0 can be the link. CONWBW's unit is
  the patch point `CONUNT`.
* **NITWBW** calls TIKNIT. In a system without TIKWBW, such as WBWSGL, GEN
  resolves the call to a dummy routine that does nothing.

## Disks (DSKWBW)

The drive byte in DSKAST is the HBIOS disk unit in the low nibble and, for a
hard disk, the slice in the high nibble. For example, `02,DSKDRA` is unit 2
slice 0, and `12,DSKDRA` is unit 2 slice 1. DSKWBW works with current HBIOS
(3.5 and later):

* hd1k disks (1024 directory entries, slices inside a type 2E partition)
  and hd512 disks (512 entries, slices from LBA 0). HBIOS EXT_SLICE finds
  where each slice starts. On a ROM without EXT_SLICE, DSKWBW falls back to
  hd512 slices from LBA 0.
* The ROM and RAM disk sizes come from HBIOS (DIOCAP).
* Reads and writes of several sectors work, which FASLOD uses.
* Writes to the ROM disk are ignored, whatever unit it is.

This was tested in SIMH: files TurboDOS wrote to hd1k and hd512 slices
pass `fsck.cpm`.

## Testing in SIMH

See [docs/simh-test.md](docs/simh-test.md).

## Phase 2: SC126 with a W5500 (CKTW55)

CKTW55 is CKTWBW for Ethernet: a WIZnet W5500 on the Z180's clocked
serial port (CSIO), selected by RTC latch bit 3, which is the SC126's
second SD card select. The W5500 runs one UDP socket, and every datagram
holds one tdfsd Ethernet frame. tdfsd takes them on its `ether = udp:`
port, needs no change and no root rights, and can be on another subnet.

Build `W55NET.SYS` (non-banked) or `W55BNK.SYS` (banked) the same way as
WBWNET and WBWBNK, with `M80 =CKTW55` in place of `M80 =CKTWBW`. Set the
addresses in `w55net.par` or `w55bnk.par`:

| Patch | Default | Meaning |
|---|---|---|
| `W5MAC` | 02,00,54,44,01,26 | Our Ethernet address. Give every board its own |
| `W5IP` | 192.168.0.126 | Our IP address |
| `W5MASK` | 255.255.255.0 | Subnet mask |
| `W5GW` | 192.168.0.1 | Gateway, for a tdfsd on another subnet |
| `W5PORT` | (1B64) = 7012 | Our UDP port |
| `PEERIP` | 192.168.0.22 | tdfsd's IP address |
| `PEERPT` | (1B63) = 7011 | tdfsd's UDP port |
| `PEERAD`, `HELNOD` | (0101), (0100) | As in CKTWBW |
| `W5LAT` | 2D | The RTC latch value HBIOS leaves between its calls (I2C SCL, both SD selects off, DS1302 idle) |
| `W5CSB` | 08 | The latch bit that selects the W5500, active low |
| `W5CNTR`, `W5RTC` | 0CA, 0C | CSIO CNTR port (TRDR is the next) and RTC latch port |

On the Linux side, tdfsd listens on the UDP port:

```
ether = udp:0.0.0.0:7011
```

This has been tested only in EmulatorKit, which got a W5500 model for it
(the TurboDOS lab, `EmulatorKit` branch `lab-w5500`), not yet on a real
SC126. See [docs/sc126-w5500.md](docs/sc126-w5500.md) for the wiring and
what to check on real hardware.
