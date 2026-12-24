TurboDOS 1.44 for Z80 RomWBW computers, standalone
==================================================

START IN SIMH
  altairz80 turbodos.sim

  Needs AltairZ80 from open-simh (github.com/open-simh/simh). The files
  turbodos.sim, turbodos-z80.img and SBC_simh.rom belong in one directory.
  SBC_simh.rom is RomWBW for the SIMH SBC, by Wayne Warthen, under the GNU
  AGPL version 3 (github.com/wwarthen/RomWBW; our settings are in
  docs/simh/SBC_simh_tdfs.asm of github.com/TurboDOS/RomWBW).
  Ctrl-E, then "exit", leaves SIMH.

START ON A REAL BOARD
  Write turbodos-z80.img to a disk or card and type the number of its
  RomWBW disk unit at the "Boot" prompt. The systems on the disk expect
  unit 2. For another unit (an SD card on the SC126 is 4) change DSKAST in
  WBWSA.PAR, WBWSAB.PAR and WBWSALD.PAR and rebuild, in SIMH for example.
  This disk has not been tried on a real board yet.

DRIVES
  A:  system disk, every TurboDOS command. They run from any user area.
  B:  the sources and what is built from them:
        user 3   TurboDOS: every module (.MAC), .PKG lists, .REL
        user 4   RomWBW drivers, .GEN and .PAR of every system, .SYS
  C:  user 5   the files of the 1986 release that are not commands:
               packages, objects, board drivers, .GEN and .PAR
  D:  empty
  E:  RAM disk      F:  ROM disk

REBUILD EVERYTHING FROM SOURCE
  0A>B:
  0B>3:
  3B>DO REBUILD            about a minute in SIMH; it ends in user 4
  4B>DO INSTALL            put the new system on A: and in the boot tracks

  REBUILD runs two DO files, which you can also run alone:
    BUILDOS   in user 3: M80 for every module, PACKAGE for the STD packages
    BUILDWBW  in user 4: M80 for the drivers, GEN for every system
  M80 writes "No  Fatal error(s)" after each module.
  INSTALL keeps the old files as A:OSMASTER.BAK and A:OSLOAD.BAK, then
  start again. If the new system doesn't work, use the copy you made of
  turbodos-z80.img before the installation.

THE SYSTEMS IN USER 4
  WBWSAB  standalone, banked, 61K for programs. This one is on A:
  WBWSA   standalone, not banked, 42K for programs (A:OSNONBNK.SYS)
  WBWSGL  single user, smallest
  WBWNET, WBWBNK    with the drives of tdfsd over a serial line
  W55NET, W55BNK    the same over a W5500 Ethernet module
  WBWSALD, WBWLOAD  the loader, OSLOAD.COM

  The banked systems go through SYSMOVE (WBWSABM.SYS is the result), or
  OSLOAD can't load them. WBWBOOT puts the loader in the boot tracks.

CHANGED FROM 1.43
  No serial numbers, DATE and DIR with the right year after 1999, and patch
  1.43-01 is in FILMGR: don't put it in a .PAR file. LOGON and LOGOFF are
  those of 1986 and have the old year problem.

M80.COM is Microsoft's MACRO-80. Sources: github.com/TurboDOS
