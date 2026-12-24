#!/usr/bin/env python3
"""Make RomWBW hd1k slices and disk images with TurboDOS files in user areas.

  hd1k.py slice OUT.sl USER=DIR ...     an 8 MB slice; DIR's files go to that user
          a file in user 0 that is a .COM or .CMD gets the global attribute (t2),
          so that every user area can run it
  hd1k.py disk OUT.img SLICE ...        a disk with one 2E partition; the first
          [--boot OSLOAD.COM]           slice gets the TurboDOS loader in its boot tracks
  hd1k.py extract IN.img SLICE USER DIR copy one user area of a disk's slice to DIR

Text files (by type) are padded with 1AH, and must have CR LF line ends already.
"""
import os, struct, sys

SLICE, RESERVED, BLOCK = 8 << 20, 16 << 10, 4096
NBLK, NDIR = 2044, 1024
PART = 2048                     # first sector of the partition


def split(name):
    base, _, ext = name.upper().partition('.')
    if not base or len(base) > 8 or len(ext) > 3 or '.' in ext or not name.isascii():
        sys.exit(f'{name}: not an 8.3 name')
    return base.ljust(8) + ext.ljust(3)


def make_slice(out, areas):
    img = bytearray(b'\xe5' * SLICE)
    img[:RESERVED] = bytes(RESERVED)
    block, slot = NDIR * 32 // BLOCK, 0
    for area in areas:
        user, _, folder = area.partition('=')
        user = int(user)
        for name in sorted(os.listdir(folder)):
            data = open(os.path.join(folder, name), 'rb').read()
            data += b'\x1a' * (-len(data) % 128)
            fn = bytearray(split(name).encode())
            if user == 0 and name.upper().endswith(('.COM', '.CMD')):
                fn[9] |= 0x80
            recs = len(data) // 128
            for k in range(max(1, (recs + 255) // 256)):
                r = min(256, recs - 256 * k)
                chunk = data[k * 32768:k * 32768 + r * 128]
                ptr = []
                for i in range(0, len(chunk), BLOCK):
                    if block >= NBLK:
                        sys.exit(f'{out}: disk full at {name}')
                    at = RESERVED + block * BLOCK
                    img[at:at + len(chunk[i:i + BLOCK])] = chunk[i:i + BLOCK]
                    ptr.append(block)
                    block += 1
                ex = 2 * k + (r > 128)
                ent = struct.pack('<B11sBBBB8H', user, bytes(fn), ex & 31, 0, ex >> 5,
                                  r - 128 if r > 128 else r, *(ptr + [0] * (8 - len(ptr))))
                if slot >= NDIR:
                    sys.exit(f'{out}: directory full at {name}')
                img[RESERVED + slot * 32:RESERVED + slot * 32 + 32] = ent
                slot += 1
    open(out, 'wb').write(img)
    print(f'{os.path.basename(out)}: {slot} of {NDIR} directory entries, {(NBLK - block) * 4} KB free')


def boot_tracks(loader):
    """Boot record and loader from sector 2 on, as WBWBOOT.MAC writes them."""
    prog = loader + bytes([0x21, 0x5C, 0, 0x36, 0, 0x23, 6, 11, 0x36, 0x20, 0x23, 0x10, 0xFB,
                           6, 20, 0x36, 0, 0x23, 0x10, 0xFB, 0xAF, 0x32, 0x80, 0, 0xC3, 0, 1])
    rec = bytearray(512)
    rec[384:386] = b'\x5a\xa5'
    rec[480:] = struct.pack('<BHBBBB16sBHHHH', 0, 0, 1, 0x43, 0, 0, b'TurboDOS Z80    ', 0x24, 0,
                            0x100, 0x100 + len(prog), 0x100 + len(loader))
    if len(prog) > RESERVED - 3 * 512:
        sys.exit('the loader does not fit in the boot tracks')
    return bytes(rec) + prog


def make_disk(out, slices, loader):
    img = bytearray(PART * 512 + SLICE * len(slices))
    img[446:462] = struct.pack('<BBBBBBBBII', 0, 0xFE, 0xFF, 0xFF, 0x2E, 0xFE, 0xFF, 0xFF,
                               PART, len(slices) * SLICE // 512)
    img[510:512] = b'\x55\xaa'
    for i, s in enumerate(slices):
        img[PART * 512 + i * SLICE:PART * 512 + (i + 1) * SLICE] = open(s, 'rb').read()
    if loader:
        b = boot_tracks(open(loader, 'rb').read())
        img[PART * 512 + 1024:PART * 512 + 1024 + len(b)] = b
    open(out, 'wb').write(img)


def extract(image, number, user, folder):
    with open(image, 'rb') as f:
        mbr = f.read(512)
        start = next(struct.unpack_from('<I', mbr, 454 + 16 * i)[0] for i in range(4) if mbr[450 + 16 * i] == 0x2E)
        f.seek(start * 512 + int(number) * SLICE + RESERVED)
        d = f.read(SLICE - RESERVED)
    files = {}
    for e in (d[i:i + 32] for i in range(0, NDIR * 32, 32)):
        if e[0] != int(user):
            continue
        name = bytes(c & 127 for c in e[1:12]).decode()
        k = ((e[14] << 5) + e[12]) // 2
        recs = (e[12] & 1) * 128 + e[15]
        body = b''.join(d[p * BLOCK:(p + 1) * BLOCK] for p in struct.unpack_from('<8H', e, 16))
        files.setdefault(name, {})[k] = body[:recs * 128]
    os.makedirs(folder, exist_ok=True)
    for name, parts in files.items():
        fn = (name[:8].strip() + '.' + name[8:].strip()).rstrip('.')
        open(os.path.join(folder, fn), 'wb').write(b''.join(parts[k] for k in sorted(parts)))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['slice'] and len(a) > 1:
        make_slice(a[1], a[2:])
    elif a[:1] == ['disk'] and len(a) > 2:
        loader = None
        if '--boot' in a:
            loader = a.pop(a.index('--boot') + 1)
            a.remove('--boot')
        make_disk(a[1], a[2:], loader)
    elif a[:1] == ['extract'] and len(a) == 5:
        extract(*a[1:])
    else:
        sys.exit(__doc__)
