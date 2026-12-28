#!/usr/bin/env python3
"""Rebuild everything inside the Z80 release image, install it and start again.

usage: imgtest.py DIR [ALTAIRZ80]     DIR: the turbodos-z80 of mkz80.sh, with the ROM

Works on a copy. Deletes the objects and systems on B:, runs DO REBUILD and DO
INSTALL in SIMH, starts the installed system and compares every file of A: and
B: and the boot tracks with the image as it was. Takes about a minute.
Needs pexpect.
"""
import os, re, shutil, subprocess, sys, tempfile, time
import pexpect

src = os.path.abspath(sys.argv[1])
simh = shutil.which(sys.argv[2] if len(sys.argv) > 2 else 'altairz80') or sys.exit('no altairz80')
tmp = tempfile.mkdtemp(prefix='z80img-')
run = shutil.copytree(src, f'{tmp}/run')
log = open(f'{tmp}/log', 'w')
PROMPT = r'\r\n\d+[A-P]>'


def start():
    p = pexpect.spawn(os.path.abspath(simh), ['turbodos.sim'], cwd=run, encoding='latin1', timeout=40)
    p.logfile_read = log
    p.expect(PROMPT)
    time.sleep(0.5)
    return p


def cmd(p, line, last=None, seconds=60):
    for c in line + '\r':           # SIMH loses characters that come at once
        p.send(c)
        time.sleep(0.004)
    out = ''
    if last:
        p.expect(last, timeout=seconds)
        out = p.before
    p.expect(PROMPT, timeout=seconds)
    return (out + p.before).replace('\r', '')


def stop(p):
    p.send('\x05')
    p.expect('sim>')
    p.sendline('exit')
    p.expect(pexpect.EOF)


def files(image, number, user, name):
    here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run([sys.executable, f'{here}/hd1k.py', 'extract', image, number, user, f'{tmp}/{name}'], check=True)
    return {f: open(f'{tmp}/{name}/{f}', 'rb').read() for f in os.listdir(f'{tmp}/{name}')}


p = start()
for line in ('B:', '3:', 'DELETE *.REL ;N', '4:', 'DELETE *.REL ;N', 'DELETE *.SYS ;N', 'DELETE *.COM ;N', '3:'):
    cmd(p, line)
t = time.time()
out = cmd(p, 'DO REBUILD', 'SYSMOVE W55BNK.SYS', 300)
print(f'DO REBUILD: {time.time() - t:.0f} s, {len(re.findall("No  Fatal", out))} modules without errors')
cmd(p, 'DO INSTALL', r'COPY 3:DIR\.COM 0A:')    # the last line that mkz80.sh adds to INSTALL.DO
stop(p)
p = start()
print(cmd(p, 'DIR A:*.SYS'))
stop(p)

bad = 0
old, new = f'{src}/turbodos-z80.img', f'{run}/turbodos-z80.img'
for number, user in (('0', '0'), ('1', '3'), ('1', '4')):
    a, b = files(old, number, user, f'old{user}'), files(new, number, user, f'new{user}')
    diff = [f for f in a if a[f] != b.get(f)]
    bad += len(diff)
    print(f'user {user}: {len(a)} files, different: {" ".join(diff) or "none"}')
boot = [open(f, 'rb').read((1 << 20) + 16384)[1 << 20:] for f in (old, new)]
bad += boot[0] != boot[1]
print('boot tracks:', 'same' if boot[0] == boot[1] else 'DIFFERENT')
print('PASS' if not bad else 'FAIL', tmp)
sys.exit(bad > 0)
