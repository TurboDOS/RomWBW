# RomWBW
Distribution of TurboDOS for RomWBW based SBCs

TurboDOS 1.43 (Z80) drivers for single-board computers that run
[RomWBW](https://github.com/wwarthen/RomWBW): RC2014, SC126 and the other
boards it supports. The drivers do all their I/O through RomWBW HBIOS
calls, so one set of modules works on every RomWBW board.

## Files

| File | What it is |
|---|---|
| `nitwbw.mac` | Hardware initialisation (HDWNIT) |
| `conwbw.mac` | Console driver: the HBIOS console unit |
| `dskwbw.mac` | Disk driver: HBIOS disk units |
| `bnkwbw.mac` | Bank-select driver: HBIOS banks |
| `somwbw.mac` | Sign-on message area |
| `debugwbw.mac` | Debug output routines (DEBUGM, DEBUGH, ...) |
| `tikwbw.mac` | System tick from the HBIOS timer, clock set from the HBIOS RTC |
| `cktwbw.mac` | Network circuit driver to tdfsd over an HBIOS serial unit |
| `wbwload.gen/.par` | Loader OSLOAD |
| `wbwsgl.gen/.par` | Single-user system, local disks only |
| `wbwnet.gen/.par` | Network master: local disks plus the drives of tdfsd |
| `docs/sc126-w5500.md` | Plan for phase 2: a W5500 Ethernet module on the SC126 |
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
is built without `;K`. Copy the .SYS file to OSMASTER.SYS for OSLOAD.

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

## Phase 2: SC126 with a W5500

See [docs/sc126-w5500.md](docs/sc126-w5500.md).
