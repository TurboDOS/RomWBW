# Setup Guide: WIZnet W5500 + TurboDOS 1.44 on SC126 (RomWBW)

This guide walks through setting up a real **SC126** (Z8S180) with a **WIZnet W5500** SPI Ethernet module and **RomWBW** to run **TurboDOS 1.44** over Ethernet against `tdfsd` on a Linux host.

For driver internals and design notes, see [sc126-w5500.md](sc126-w5500.md).

---

## 1. Hardware & Wiring

| W5500 Pin | SC126 Signal | Notes |
|---|---|---|
| `SCLK` | Z180 CSIO `CKA` | SPI Mode 3 (clock idles high) |
| `MOSI` | Z180 CSIO `TXS` | Shared with `SD0` |
| `MISO` | Z180 CSIO `RXS` | Shared with `SD0` |
| `SCSn` | RTC latch bit 3 (I/O `0x0C`, mask `0x08`, active low) | SC126 second SPI chip select |
| `RSTn` | Pull-up to 3.3 V | Driver uses W5500 software reset |
| `INTn` | Not connected | Driver polls |
| `3V3`, `GND` | 3.3 V supply (≥ 200 mA headroom) | W5500 I/Os are 5 V tolerant |

### Optional Hardware Check in CP/M
If you already have `WIZDBG.COM` on the SC126, verify the W5500 responds over CSIO before booting TurboDOS:

```text
C:WIZDBG G 00 39 1
```
Expected: `00:0039 04` (`VERSIONR = 0x04`).

```text
C:WIZDBG G 00 2E 1
```
Expected: bit 0 set (for example `00:002E BF` = Link UP, 100 Mbps Full Duplex).

---

## 2. RomWBW Requirements (and Upgrading)

**Recommended ROM:** RomWBW **v3.5+** (`SCZ180_sc126_std.rom`, verified with **v3.7.0-dev.27**).

Why v3.5+ matters on a 512 KB SC126:
- Standard `SCZ180_sc126_std` uses a **256 KB RAM disk** (`MD0`), leaving free AUX RAM banks so **banked** TurboDOS (`OSETHER.SYS`, OS in bank `8EH`, TPA in bank `8DH`) can run.
- `SDCNT = 1` (`SD0` only), so HBIOS leaves RTC latch bit 3 alone for the W5500.
- Older RomWBW **v3.0.x** ROMs use a 384 KB RAM disk (leaving no free AUX bank for banked TurboDOS — use non-banked `OSETHNB.SYS` there) and lack HBIOS `EXT_SLICE` (`0xE0`). Make sure your `DSKWBW` includes the `SYSVER >= 35H` guard (commit `2d2e908` or later) if booting on v3.0.x.

### Flashing RomWBW on the SC126
1. Fit the SC126's **Flash Write Enable** jumper.
2. Copy `SCZ180_sc126_std.rom` (512 KB) and `FLASH.COM` (FLASH4 v1.3.9+) to a local drive (e.g. `C:` on `IDE0:0`).
3. Boot into **CP/M 2.2** (do not flash from inside TurboDOS) and verify chip detection:
   ```text
   C:FLASH
   ```
   Confirm it reports `Flash memory chip ID is 0xBFB7: 39SF040 (512KB)`.
4. Write and verify:
   ```text
   C:FLASH WRITE SCZ180.ROM
   ```
   Wait for `Verify (128 sectors) complete: OK!`.
5. Remove the Flash Write Enable jumper and press **Reset**.
6. Verify the boot banner shows `ROM VERIFY: 00 00 00 00 PASS`, `MD0: TYPE=RAM ... SIZE=256KB`, and `SD: MODE=SC OPR=0x0C CNTR=0xCA TRDR=0xCB DEVICES=1`.

---

## 3. Configure `tdfsd` on the Linux Host

In `tdfsd.conf`, bind the UDP Ethernet listener on a LAN-reachable address (not `127.0.0.1`):

```ini
node       = 0x0101
controller = yes
ether      = udp:0.0.0.0:7011
```

If using `turbodos-lab`, `lab` generates `run/tdfsd.conf` with `ether = udp:0.0.0.0:$TDFSD_ETHER`. Restart `tdfsd` and confirm the socket is listening on `0.0.0.0:7011`:

```bash
ss -ulnp | grep 7011
```

Ensure host firewall rules allow UDP port `7011` from the SC126's IP address.

---

## 4. Build `WBWLOAD.COM` and `OSETHER.SYS`

### Configure the `.PAR` File
Start from `w55bnk.par` (banked) or `w55net.par` (non-banked) and edit the network and disk assignments for your SC126:

```asm
; Network: ask tdfsd (0101) to assign us a node dynamically
NMBCKT = 1
CKTAST = (0100),CKTDRA
DEFDID = (0101)
HELNOD = (0100)

; W5500 UDP settings (bytes in hex, MSB first; ports are 16-bit hex words)
W5MAC  = 02,00,54,44,01,27     ; Unique MAC for this SC126
W5IP   = 0C0,0A8,00,22         ; SC126 IP (example: 192.168.0.34)
W5MASK = 0FF,0FF,0FF,00        ; Netmask (255.255.255.0)
W5GW   = 0C0,0A8,00,01         ; Gateway (192.168.0.1)
W5PORT = (1B64)                ; Local UDP port (7012)
PEERIP = 0C0,0A8,00,16         ; tdfsd host IP (example: 192.168.0.22)
PEERPT = (1B63)                ; tdfsd UDP port (7011)

; Drives A-J = tdfsd A-J; K-O = local HBIOS units:
;   00 = MD0 (RAM), 01 = MD1 (ROM), 02 = IDE0:0, 04 = SD0:0, 14 = SD0:1
DSKAST = 80,(0101),81,(0101),82,(0101),83,(0101),84,(0101),85,(0101),86,(0101),87,(0101),88,(0101),89,(0101),00,DSKDRA,01,DSKDRA,02,DSKDRA,04,DSKDRA,14,DSKDRA,0FF,(0000)
```

> **Important:** TurboDOS `GEN` requires **CP/M CRLF (`\r\n`)** line endings in `.PAR` files. A Unix LF-only `.PAR` file will be silently ignored after the first `;` comment line, leaving the assembly defaults!

### Configure `wbwload.par`
Put the HBIOS unit holding your `.SYS` file first in `DSKAST` (so it becomes `WBWLOAD`'s drive `A:`):
- `02` for `IDE0:0` (CP/M `C:`)
- `04` for `SD0:0` (CP/M `G:`)

Example for `IDE0:0`:
```asm
DSKAST = 02,DSKDRA,00,DSKDRA,01,DSKDRA,03,DSKDRA
LOADFN = 0,"OSMASTER","SYS"
MEMTOP = (0)
```

### Assemble and Generate
Ensure `cktw55.rel` and `dskwbw.rel` are assembled from the current `cktw55.mac` and `dskwbw.mac` (with commit `2d2e908` or later), then generate:

```text
M80 =cktw55
M80 =dskwbw
GEN WBWLOAD.COM
```

For **banked** TurboDOS (`OSETHER.SYS`, recommended on RomWBW v3.5+):
```text
GEN W5REALB.SYS ;K8000 ;UF8D0
python3 RomWBW/tools/sysmove.py w5realb.sys OSETHER.SYS
```

For **non-banked** TurboDOS (`OSETHNB.SYS`, required if no AUX bank is free):
```text
GEN W5REAL.SYS ;UF8D0
```

---

## 5. Transfer Files to the SC126

Copy `WBWLOAD.COM` and `OSETHER.SYS` onto the SC126's `C:` (`IDE0:0`) or `G:` (`SD0:0`) drive:
- **Over serial (XMODEM)** in CP/M (115200 8N1, 128-byte CRC mode):
  ```text
  C:XM RX C:WBWLOAD.COM
  C:XM RX C:OSETHER.SYS
  ```
- **Or offline** by writing them into the CF/SD disk image with `cpmcp`.

---

## 6. Boot TurboDOS over Ethernet

1. Press **Reset** on the SC126.
2. At `Boot [H=Help]:`, enter **`C`** to boot CP/M 2.2 (`B>`).
3. Load TurboDOS:
   ```text
   C:WBWLOAD A:OSETHER.SYS
   ```
   *(Because `wbwload.par` maps `IDE0:0` as unit `A:`, `A:OSETHER.SYS` loads `OSETHER.SYS` from CP/M's `C:`.)*

   Optional: to boot with `C:WBWLOAD` and no arguments, copy `C:OSETHER.SYS` to `C:OSMASTER.SYS`.

Expected console output:
```text
Copyright 1986, Software 2000, Inc.
A:OSETHER.SYS loading from 8300 to F839, size 753A

Banked: OS bank 8E H, TPA bank 8D H
TurboDOS 1.44, (c) 1986 Software 2000, Inc., 2026 Lodden Services, LLC
Circuit:    , Node:
0A>
```

---

## 7. Verify Operation

1. **On the Linux host**, check `tdfsd.log`:
   ```text
   link 10: udp:0.0.0.0:7011/02:00:54:44:01:27 is node 0x0125 (assigned)
   ```
2. **On the SC126**:
   - `DIR A:` — lists remote `tdfsd` drive `A:`
   - `DIR N:` — lists local `SD0:0` (verifies shared Z180 CSIO bus)
   - `COPY A:TASM.CMD N:TEST.BIN` then `COPY N:TEST.BIN B:TEST.BIN` — verifies bidirectional Ethernet + shared CSIO SD access (~5–11 KB/s depending on target disk)

---

## 8. Troubleshooting

| Symptom | Cause & Fix |
|---|---|
| `BNKWBW: no free RAM bank for the TPA` | RAM disk is too large (e.g. 384 KB on RomWBW v3.0.1). Upgrade to RomWBW v3.5+ (`SCZ180_sc126_std`, 256 KB RAM disk) or boot non-banked `OSETHNB.SYS`. |
| HBIOS `PANIC` with `BC=E0xx` | RomWBW < v3.5 does not implement `EXT_SLICE` (`0xE0`). Rebuild with `dskwbw.mac` commit `2d2e908`+ (which checks `SYSVER >= 35H`) or upgrade RomWBW. |
| `SD0: READY TIMEOUT` during `COPY` between `tdfsd` and `SD0` | `cktw55.mac` must clock a trailing `0xFF` after deselecting W5500 so Z180 `TXS` (MOSI) is left high for HBIOS `sd.asm`. Rebuild with `cktw55.mac` commit `2d2e908`+. |
| Prompt is `31A}` and `W5IP`/`W5MAC` didn't take effect | `.PAR` file had Unix LF (`\n`) instead of CP/M CRLF (`\r\n`). Convert to CRLF and re-run `GEN`. |
| TurboDOS boots but `A:` is not ready / no `tdfsd.log` activity | Verify `tdfsd.conf` uses `ether = udp:0.0.0.0:7011` (not `127.0.0.1`), `W5MAC` is unique on the network, `PEERIP` matches the Linux host, and `ip neigh` shows the SC126's ARP entry. |
| Dropped characters when pasting fast over 115200 serial | `W5XFR` disables interrupts for one SPI frame (~2 ms for 202 bytes). Normal typing is unaffected; for scripted input, pace by waiting for character echo. |
