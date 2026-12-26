---
name: turbodos-drivers
description: Use before writing, changing or reviewing a TurboDOS driver (Z80 .MAC or 8086 .A) or a system build (.GEN/.PAR, GEN, TLINK, OSLOAD), on any board.
---

# TurboDOS drivers and system generation

Load this before you plan, write, change or review a TurboDOS driver or a
`.GEN`/`.PAR` file, Z80 or 8086. It collects the rules of the Implementor's
Guides and John's own rules. The guide wins over habit; when the guide and
existing code disagree, tell John before you pick one.

The guides are in TurboDOS86 `docs/manuals/` (on GitHub:
https://github.com/TurboDOS/TurboDOS86/tree/main/docs/manuals; in cloud
sessions also `/mnt/project-files/turbodos_markdown/`; on nexus2
`/home/jrl/turbodos_docs/markdown/`). ZIG = `z80-implementors-guide/`, IIG =
`8086-implementors-guide/`. Chapter files: 1 architecture, 2 system
generation, 4 coding conventions, 5 driver interface, appendix A (Z80) or B
(8086) the sample drivers.

## Step 1: read before you plan

1. Read the chapter 5 section for the kind of driver you are writing
   ("Console Driver", "Printer Driver", "Disk Driver", "Bank-Select Driver",
   "Network Driver", "Comm Driver", "Clock Driver", "Bootstrap"), and
   "General Notes" and "Initialization".
2. Read chapter 4 "Task Dispatching", "Interrupt Service", "Poll Routines"
   and, on Z80, "Special Segments".
3. Read the sample driver in the appendix, and the shipped modules that call
   your driver (TurboDOS86 `*.A`, TurboDOS_Z80 `*.MAC`).
4. For a `.GEN`/`.PAR` change, read chapter 2 "Patch Points" and "Network
   Tables", and chapter 1 "Standard Packages".
5. Name the chapters you read in the plan and in the pull request.

## Step 2: John's rules

1. **Follow the guides as closely as possible** (John, 2026-12-26).
2. **One driver per device type, each in its own module.** No omnibus
   driver for several kinds of disk; one small common module for shared code
   (bank copies and the like) is fine. The `.GEN` lists the driver modules
   and the `.PAR` ties them to letters and units through DSKAST, CONAST,
   PTRAST and CKTAST, so those two files show which driver serves what.
   (ZIG5/IIG5 "General Notes": "it is easier to reconfigure TurboDOS ... if
   the driver for each device is packaged as a separate module"; ZIG2/IIG2
   "Patch Points", "Network Tables".)
3. **One-time setup in the init segment.** On Z80, code and data used only at
   cold start go under `?INIT?` (`.INIT.#` in PASM). They load in the TPA
   and leave the resident system and bank 0 free. Code that runs again, such
   as setup after a disk change, stays resident. (ZIG5 "Initialization",
   ZIG4 "?INIT? Segment".) The 8086 guide has no init segment.
4. **Standard loader.** Load TurboDOS with OSLOAD built by GEN/TLINK from
   STDLOADR, reading the `.SYS` file, not a loader of our own (ZIG1/IIG1
   "TurboDOS Loader", ZIG2/IIG2 "Sysgen Procedure"). When it is started from
   a CP/M that already has an OSLOAD, give ours another name (TDLOAD on the
   Min-eZ).
5. **Match CP/M** when CP/M starts TurboDOS: the same drive letters, and the
   memory sizing the BIOS does (RAM disk size and place), read at start-up
   from the BIOS's own result rather than fixed in the `.PAR` file. Don't
   test RAM that holds a disk.
6. **Slave reset and download belong in the circuit driver**, after the
   zero-length message that ends recovery, as in MCNCPS (TurboDOS86
   `MCNCPS.A`; ZIG5/IIG5 "Network Driver").
7. Earlier rules that stand: RomWBW OSLOAD must not test or clear memory
   (`MEMTOP = (0)`, the patch point in ZIG2 "Patch Points").

## Step 3: the interface (chapter 5)

* **Names.** Entry points end in `@` (M80) or `_` (TASM): `CONDR@`,
  `LSTDR@`, `DSKDR@`, `CKTDR@`. GEN/TLINK rename successive definitions to
  `...A`, `...B`, and the tables refer to those. `HDWNIT::` does the
  hardware initialisation, usually by calling each driver's init routine.
  M80 names are 6 characters.
* **Registers.** Z80: preserve the stack and X, Y. 8086: preserve CS, DS,
  SS, SP, SI and DI. The rest are free.
* **HDWNIT** is called with interrupts off. It must not enable interrupts or
  call WAIT# or DELAY#.
* **Console** (number in B/CH, operation in E/DL): 0 status (A=-1 and the
  character in C, without consuming it, and without dispatching), 1 input,
  2 output, 8/9 error-message mode on/off (CR-LF on a simple console), 10
  conditional output (A=0 if it would have to wait). Keep 0, 2 and 10 short.
* **Printer**: 2 print C, 7 end of job.
* **Disk** (PDR packet at X/SI): 0 read and 1 write return A=0 or -1;
  2 returns the 11-byte DST address and A=-1 on success, A=0 if not ready
  or unknown (DST byte 0 bit 7 = fixed disk, bit 6 = EXM 0); 3 ready (A=-1);
  4 format a track. A request never crosses a track.
* **Bank select** (Z80): `SELBNK::` under `?BANK?`, selects bank A (0 or 1),
  keeps all other registers. Interrupt handlers must work in either bank.
  DMA only into or out of bank 0.
* **Network** (`CKTDR`, buffer at DE/DX, C/CL 0 receive, 1 send): skip the
  two linkage words, send or receive the 11-byte header and body, return
  A=0, or A=-1 with the crashed node in DE/DX. After reporting a crash,
  accept nothing from that node until the zero-length recovery message.
* **Clock**: an interrupt 50-60 times a second calls DLYTIC# every tick and
  RTCSEC# every second, and exits through ISRXIT#.
* **8086 only**: a MEMTBL is required (regions in paragraphs, never the
  first 0x40) (IIG5 "Memory Table"). Since 1.43 the small memory model: code
  under `LOC Code#`, data under `LOC Data#`, the poll node in the data
  segment as `WORD 0,0,&ROUTINE`, and never assume CS = DS (IIG1 "Memory
  Model", IIG4 "Poll Routines").

## Step 4: coding conventions (chapter 4)

* Waiting: WAIT#/SIGNAL# on a semaphore, DELAY#, or a poll routine linked
  with LNKPOL# that signals at most once and unlinks itself. "All driver
  delays should be accomplished via WAIT# or DELAY#, never by spinning in a
  loop."
* Mutual exclusion: a semaphore with count 1.
* Interrupts: Z80 handlers switch to INTSTK# (saving SP in INTSP#) and end
  with EI/RETI; 8086 handlers call GETSDS# before any TurboDOS routine or
  DS data and end with IRET. Only the periodic clock handler exits through
  ISRXIT#, no more than about 60 times a second.
* Memory: ALLOC#/DEALOC#; ALLOC# does not zero.
* Undefined externals resolve to a dummy: calling or loading one is safe,
  storing into one is not.
* `?PAGE?` for page-aligned code or data (mode 2 vectors).

## Step 5: system generation (chapter 2)

* Z80: `GEN name.SYS ;options` reads `name.GEN` (modules) and `name.PAR`
  (`location = value`; a value over 255 or in parentheses is a word).
  `;Kxxxx` banked (common base), `;Uxxxx` upper limit, `;Lxxxx` lower,
  `;M` map, `;S` symbols, `;X` list undefined references.
* 8086: TLINK with `.GEN`/`.PAR`; `[x]` is an IP-relative word.
* Start from a standard package (STDSINGL, STDSPOOL, STDMASTR, STDSLAVE,
  STDSLAVX, STDLOADR ...) plus optional modules and your drivers.
* Settings a builder may change are public patch points set in the `.PAR`
  file. Document each one in the driver header and the README.
* 1.44 modules carry no serial number; a 1.43 `.PAR` must lose the patch
  1.43-01 lines (`OPNFIL+...`).

## Step 6: before the pull request

* Hardware that forces an exception: say what and why in the driver header,
  the README and the pull request.
* Add a line to the driver's edit history (`MM/DD/YY jrl ...`) where the
  repository keeps one.
* Build every system that links the driver, and run the repository's
  checks (its AGENTS.md "Build and test"). Report what you could not test.
* Compare resident size and free bank 0 memory before and after a change
  that moves code between segments.
