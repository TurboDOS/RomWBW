#!/bin/bash
# Build the standalone Z80 release: TurboDOS for RomWBW, from source.
#
#   release/mkz80.sh [OUTDIR]          (default: work/release)
#
# Makes OUTDIR/turbodos-z80/: turbodos-z80.img (hd1k disk), turbodos.sim for
# SIMH AltairZ80, README.TXT, and the ROM if ROM= names one. The disk boots
# TurboDOS by itself and holds every source and DO files that rebuild it.
#
#   release/mkz80.sh kit OUTDIR [PREFIX]
#
# only makes the kit, one directory for each user area (3 TurboDOS_Z80, 4
# RomWBW, 5 the 1986 files). PREFIX goes in front of every Z80 command in the
# DO files: "TZ80 " for 8086 TurboDOS (TurboDOS86/release/mkpcsmp.sh).
#
# Every module is assembled here with the commands of the DO files, run under
# emu2 and TZ80, so what is tested here is what the disk does.
#
# Z80SRC  clone of TurboDOS_Z80      DISTZ80  the 1.43 Z80 distribution
# EMU     emu2 (emu2-cpm86-TurboDOS) TZ80     TZ80.CMD
set -euo pipefail
HERE=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
REPO=$(dirname "$HERE")
Z80SRC=${Z80SRC:-$HOME/src/TurboDOS_Z80}
DISTZ80=${DISTZ80:-$HOME/src/turbodos_z80}
EMU=${EMU:-$HOME/src/turbodos-lab/emu2-cpm86-TurboDOS/emu2}
TZ80=${TZ80:-$HOME/src/turbodos86/TZ80.CMD}
ROM=${ROM:-}
export EMU
MODE=disk PREFIX=
if [ "${1:-}" = kit ]; then MODE=kit; shift; PREFIX=${2:-}; fi
OUT=${1:-$REPO/work/release}
for f in "$Z80SRC/OSLOAD.MAC" "$DISTZ80/M80.COM" "$EMU" "$TZ80"; do
    [ -f "$f" ] || { echo "missing: $f (see the variables in $0)" >&2; exit 1; }
done
KIT=$OUT/kit
rm -rf "${KIT:?}"
mkdir -p "$KIT"/{0,3,4,5}

up() { basename "$1" | tr a-z A-Z; }
text() {        # text FILE DEST: CR LF line ends, 1AH to the end of the record
    python3 - "$1" "$2" <<'PY'
import sys
d = open(sys.argv[1], 'rb').read().rstrip(b'\x1a\0').replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
if d and not d.endswith(b'\n'):
    d += b'\r\n'
open(sys.argv[2], 'wb').write(d + b'\x1a' * (-len(d) % 128))
PY
}

# User 3: the operating system
for f in "$Z80SRC"/*.MAC; do text "$f" "$KIT/3/$(up "$f")"; done
# The package lists, and the source of commands, once TurboDOS_Z80 has them
PKG=$HERE/z80
[ ! -d "$Z80SRC/pkg" ] || PKG=$Z80SRC/pkg
for f in "$PKG"/STD*.PKG; do text "$f" "$KIT/3/$(up "$f")"; done
CMDS=
if [ -d "$Z80SRC/cmds" ]; then
    CMDS=$(cd "$Z80SRC/cmds" && ls *.GEN | sed 's/\.GEN$//')
    for f in "$Z80SRC"/cmds/*.{MAC,GEN}; do text "$f" "$KIT/3/$(up "$f")"; done
fi
{   for f in "$Z80SRC"/*.MAC; do echo "M80 =$(basename "$f" .MAC)"; done
    for f in "$PKG"/STD*.PKG; do echo "PACKAGE $(basename "$f" .PKG)"; done
    for c in $CMDS; do echo "M80 =$c"; echo "GEN $c.COM"; done
} > "$KIT/buildos"
text "$KIT/buildos" "$KIT/3/BUILDOS.DO"
text "$HERE/z80/REBUILD.DO" "$KIT/3/REBUILD.DO"

# User 4: RomWBW drivers and systems. The distribution has the equates.
for f in drequate serial z180csio z180equ z180mac; do text "$DISTZ80/$f.mac" "$KIT/4/$(up $f.mac)"; done
for f in "$REPO"/*.{mac,gen,par} "$HERE"/z80/{*.MAC,*.GEN,*.PAR,BUILDWBW.DO,INSTALL.DO}; do
    text "$f" "$KIT/4/$(up "$f")"
done
{   cat "$HERE/z80/INSTALL.DO"
    for c in $CMDS; do echo "COPY 3:$c.COM 0A: ;N"; done
} > "$KIT/install"
text "$KIT/install" "$KIT/4/INSTALL.DO"
# Patch 1.43-01 is for the FILMGR of 1.43: it would damage one with the fix
if sed -n '/^OPNFIL::/,/^[A-Z0-9]*::/p' "$Z80SRC/FILMGR.MAC" | grep -q 'CALL.CKSPFN'; then
    echo "FILMGR has the fix of patch 1.43-01: the .PAR files go without it"
    for f in "$KIT"/4/*.PAR; do
        sed -E 's/^(OPNFIL\+3D|PATCH) *=/;FILMGR HAS IT: &/' "$f" | tr -d '\032' > "$KIT/par"
        text "$KIT/par" "$f"
    done
    rm "${KIT:?}/par"
fi

# User 5: the 1986 distribution without its commands and Lodden's equates
for f in "$DISTZ80"/*; do
    n=$(up "$f")
    case $n in
        *.COM|DSKWBW.*|NITWBW.*|SOMWBW.*|WBW*|DREQUATE.*|SERIAL.*|SERWBW.*|Z180*) ;;
        *.GEN|*.PAR) text "$f" "$KIT/5/$n" ;;
        *) cp "$f" "$KIT/5/$n" ;;
    esac
done

# User 0: every command
for f in "$DISTZ80"/*.COM; do cp "$f" "$KIT/0/$(up "$f")"; done

# Do what the DO files say, one user area after the other
run() {         # run USER DOFILE
    local u=$1 d line f
    d=$(mktemp -d)
    cp "$KIT/$u"/* "$d/"
    for f in M80 GEN PACKAGE; do cp "$KIT/0/$f.COM" "$d/"; done
    cp "$TZ80" "$d/TZ80.CMD"
    [ "$u" != 4 ] || cp "$KIT"/3/*.REL "$d/"        # COPY 3:*.REL 4: ;N
    while read -r line; do
        line=${line%%$'\r'*}
        case $line in ''|*$'\x1a'*|COPY\ *) continue ;; esac
        (cd "$d" && EMU2_CPM_LIST=- timeout 60 script -qec "$EMU TZ80.CMD ${line//;/\\;}" /dev/null < /dev/null) \
            | tr -d '\r' > "$d/log"
        case $line in
            M80*) grep -aq '^No  Fatal' "$d/log" && ! grep -aqi 'no end statement' "$d/log" ;;
            GEN*) grep -aq 'Writing output file' "$d/log" && ! grep -aqi 'violation\|disk is full' "$d/log" ;;
            SYSMOVE*) grep -aq 'moves itself down' "$d/log" ;;
            *) ! grep -aqi "can't\|invalid\|missing\|violation" "$d/log" ;;
        esac || { echo "failed: $line" >&2; cat "$d/log" >&2; exit 1; }
        for f in "$d"/*.{rel,com,sys}; do [ ! -e "$f" ] || mv "$f" "$d/$(up "$f")"; done
    done < "$KIT/$u/$2"
    cp "$d"/*.REL "$KIT/$u/"
    [ "$u" != 3 ] || for f in $CMDS; do cp "$d/$f.COM" "$KIT/3/"; cp "$d/$f.COM" "$KIT/0/"; done
    if [ "$u" = 4 ]; then
        cp "$d"/*.SYS "$KIT/4/"
        for f in "$d"/*.COM; do
            [ -e "$KIT/0/$(basename "$f")" ] && [ "$(basename "$f")" != OSLOAD.COM ] || cp "$f" "$KIT/4/"
        done
    fi
    rm -r "${d:?}"
}
run 3 BUILDOS.DO
run 4 BUILDWBW.DO
echo "Z80 kit: $(ls "$KIT"/3/*.REL | wc -l) objects in user 3, systems: $(cd "$KIT/4" && echo *.SYS)"
cp "$KIT"/4/{SYSMOVE,WBWBOOT}.COM "$KIT/0/"

if [ -n "$PREFIX" ]; then
    for f in "$KIT"/3/BUILDOS.DO "$KIT"/4/BUILDWBW.DO; do
        tr -d '\032' < "$f" | sed -E "s/^(M80|GEN|PACKAGE|SYSMOVE) /$PREFIX&/" > "$KIT/buildos"
        text "$KIT/buildos" "$f"
    done
fi
rm "${KIT:?}"/{buildos,install}
[ $MODE = disk ] || exit 0

cp "$KIT/4/WBWSALD.COM" "$KIT/0/OSLOAD.COM"
cp "$KIT/4/WBWSABM.SYS" "$KIT/0/OSMASTER.SYS"
cp "$KIT/4/WBWSA.SYS" "$KIT/0/OSNONBNK.SYS"
text "$HERE/z80/README.TXT" "$KIT/0/README.TXT"
S=$OUT/slices D=$OUT/turbodos-z80
mkdir -p "$S/none" "$D"
python3 "$HERE/hd1k.py" slice "$S/a" 0="$KIT/0"
python3 "$HERE/hd1k.py" slice "$S/b" 3="$KIT/3" 4="$KIT/4"
python3 "$HERE/hd1k.py" slice "$S/c" 5="$KIT/5"
python3 "$HERE/hd1k.py" slice "$S/d" 0="$S/none"
python3 "$HERE/hd1k.py" disk "$D/turbodos-z80.img" "$S"/{a,b,c,d} --boot "$KIT/4/WBWSALD.COM"
cp "$HERE/z80/turbodos.sim" "$HERE/z80/README.TXT" "$D/"
[ -z "$ROM" ] || cp "$ROM" "$D/SBC_simh.rom"
echo "$D: $(cd "$D" && echo *)"
