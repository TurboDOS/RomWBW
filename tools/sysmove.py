#!/usr/bin/env python3
"""Make a banked TurboDOS .SYS loadable by OSLOAD on RomWBW.

A Z80 TurboDOS .SYS file is: load address (word), length (word), then the
image, which OSLOAD reads to the load address and jumps to.  A banked system
generated with ;K8000 has most of the OS in bank 0 below 8000h, so its load
address is low (about 1200h) and the image would overwrite OSLOAD itself
(0100h-2E00h).

This puts the image at the first page above its own end instead, behind a
14-byte stub that moves it down to where it was linked and jumps there:

    LD HL,image  LD DE,linked  LD BC,length  LDIR  JP linked

usage: sysmove.py IN.SYS OUT.SYS [--top F8ED]
"""
import struct, sys

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    top = 0xF8ED   # DSKWBW's HBIOS bounce buffer: OSLOAD reads through it
    if '--top' in sys.argv:
        top = int(sys.argv[sys.argv.index('--top') + 1], 16)
        args.remove(sys.argv[sys.argv.index('--top') + 1])
    src, dst = args
    data = open(src, 'rb').read()
    load, length = struct.unpack('<HH', data[:4])
    image = data[4:4 + length]
    if len(image) != length:
        sys.exit('%s: short file (%d of %d bytes)' % (src, len(image), length))
    end = load + length
    new = (end + 0xFF) & 0xFF00          # stub and image above the linked range
    stub = bytes([0x21]) + struct.pack('<H', new + 14) \
         + bytes([0x11]) + struct.pack('<H', load) \
         + bytes([0x01]) + struct.pack('<H', length) \
         + bytes([0xED, 0xB0, 0xC3]) + struct.pack('<H', load)
    assert len(stub) == 14
    newlen = len(stub) + length
    if new + newlen > top:
        sys.exit('%s: %04X-%04X does not fit below %04X' % (src, new, new + newlen, top))
    out = struct.pack('<HH', new, newlen) + stub + image
    out += b'\x1a' * (-len(out) % 128)
    open(dst, 'wb').write(out)
    print('%s: linked %04X-%04X, now loads at %04X-%04X and moves itself down'
          % (dst, load, end, new, new + newlen))

main()
