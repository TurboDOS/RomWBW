# Testing WBWNET in SIMH

SIMH AltairZ80 runs RomWBW (the `SBC_simh` ROMs) and has a 6850 ACIA,
M2SIO, whose line can be a TCP connection. That is enough to run WBWNET
against tdfsd on one Linux machine. It is a Z80, not a Z180: the Z180
modules (BNKWBW, anything that uses Z180MAC/Z180EQU) can't be tested here.

## What you need

* [open-simh](https://github.com/open-simh/simh) AltairZ80, with
  [simh/s100_2sio.patch](simh/s100_2sio.patch) applied. The patch makes
  the M2SIO behave like a real 6850 on a network line:
  * TDRE is set when the chip leaves master reset, so HBIOS finds the ACIA.
  * Bytes written while nothing is connected are dropped instead of
    stalling the transmitter.
  * DTR is held high. The 6850 has no DTR, and with modem control on,
    SIMH drops a network connection while DTR is low.
* A RomWBW ROM built with [simh/SBC_simh_tdfs.asm](simh/SBC_simh_tdfs.asm):
  `SBC_simh_std` plus the ACIA at port 10. The ACIA becomes HBIOS character
  unit 0 and the console stays on the SIMH SIO (unit 1).
* `hd1k_combo.img` from the RomWBW build, copied to `hd1.img`.
* tdfsd listening on 127.0.0.1:7010.

## Build the systems

The link is unit 0 in this setup, so build a copy of WBWNET with
`CKTUNT = 0` (the default of 1 suits real boards, where unit 0 is the
console). Under emu2 with TZ80:

```
GEN WBWLOAD.COM
GEN WBWTST.SYS ;UF8D0       (WBWNET.GEN/.PAR copied, CKTUNT = 0)
```

GEN options after the file name need an emu2 build whose C-function 152
(parse filename) leaves DX at the end of the parsed name. TZ80 copies the
Z80 command tail from there.

Put them on slice 0 of the image with cpmtools from the RomWBW tree:

```
export DISKDEFS=RomWBW/Tools/cpmtools/diskdefs
cpmcp -f wbw_hd1k_0 hd1.img OSLOAD.COM 0:OSLOAD.COM
cpmcp -f wbw_hd1k_0 hd1.img WBWTST.SYS 0:OSMASTER.SYS
```

## Run

```
altairz80 simh/tdfs.sim
```

The script boots CP/M from disk unit 2, runs OSLOAD, and then runs DIR,
TYPE and COPY in both directions between the local slice (C:) and the
tdfsd drives (F:, G:). tdfsd's drive A: needs the Z80 `DIR.COM`,
`TYPE.COM` and `COPY.COM`, and its drive B: needs a `HELLO.TXT`.

## Things found on the way

* RomWBW built with `INTMODE = 1` drives the ACIA from its interrupt. SIMH
  raises the M2SIO interrupt only when `M2INTEN0` is set. Without that, the
  bytes come in one per timer tick (50 per second) and long frames time
  out.
* Send the boot loader key with a delay (`send after=`). Otherwise the loader
  sometimes takes it as an unknown command.
* SIMH's HDSK needs the geometry to match the image size. Otherwise it forces
  write lock.
