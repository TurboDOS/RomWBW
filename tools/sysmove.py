#!/usr/bin/env python3
"""Make a banked TurboDOS .SYS loadable by OSLOAD on RomWBW.

A Z80 TurboDOS .SYS file is: load address (word), length (word), then the
image, which OSLOAD reads to the load address and jumps to.  A banked system
generated with ;K8000 has most of the OS in bank 0 below 8000h, so its load
address is low (about 1200h) and the image would overwrite OSLOAD itself
(0100h-2E00h).

This puts the image as high as it fits below TOP (a page boundary), with a
jump in front and a 14-byte stub behind it that moves it down to where it
was linked and jumps there:

    JP stub  image...  stub: LD HL,image  LD DE,linked  LD BC,length
                             LDIR  JP linked

The image may overlap where it is linked: LDIR copies upwards and the image
sits above its link address, so no byte is overwritten before it is read,
and the stub, behind the image, is never overwritten.  So a system fits as
long as its image, plus 17 bytes, fits between OSLOAD and TOP.

usage: sysmove.py IN.SYS OUT.SYS [--top F8ED]
"""
import struct, sys

OSLOAD_END = 0x2E00   # OSLOAD runs at 0100h-2E00h: keep clear of it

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
    newlen = 3 + length + 14
    new = (top - newlen) & 0xFF00        # as high as fits, on a page
    stub = bytes([0x21]) + struct.pack('<H', new + 3) \
         + bytes([0x11]) + struct.pack('<H', load) \
         + bytes([0x01]) + struct.pack('<H', length) \
         + bytes([0xED, 0xB0, 0xC3]) + struct.pack('<H', load)
    assert len(stub) == 14
    if new < OSLOAD_END or new < load:
        sys.exit('%s: %d bytes do not fit between %04X and %04X' % (src, newlen, max(OSLOAD_END, load), top))
    jump = bytes([0xC3]) + struct.pack('<H', new + 3 + length)
    out = struct.pack('<HH', new, newlen) + jump + image + stub
    out += b'\x1a' * (-len(out) % 128)
    open(dst, 'wb').write(out)
    print('%s: linked %04X-%04X, now loads at %04X-%04X and moves itself down'
          % (dst, load, end, new, new + newlen))

main()
