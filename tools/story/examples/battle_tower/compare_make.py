"""The released Battle Tower mod against the whole mod the story tool makes: are they the same files?

  python -I tools/story/examples/battle_tower/compare_make.py <disc> <mod_make_script program> <work folder>

Makes (1) the whole mod with battle_tower.py from the disc (the story tool: decompile, edit, compile), (2) the released part with
battle_tower.py --static and the rooms' scripts with the port's make-script program (mod_make_script runs the mod's make/make.luau, into made/), then compares every file. The
released mod must have exactly the whole mod's files, byte for byte, except its own mod.json (the "make" step) and Read me.txt, and
made/'s own mod.json and log. Exit 0 = the same. The work folder holds game data (the disc's scripts): keep it under build/."""
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SAFARI = os.path.join(HERE, '..', 'battle_tower.py')


def files(root, skip=()):
    out = {}
    for dirpath, _, names in os.walk(root):
        for n in names:
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            if rel not in skip:
                out[rel] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    return out


def main():
    disc, maker, work = sys.argv[1:4]
    shutil.rmtree(work, ignore_errors=True)
    whole = os.path.join(work, 'whole')
    released = os.path.join(work, 'released', 'battle-tower')
    for cmd in ([sys.executable, '-I', SAFARI, disc, os.path.join(work, 'scratch'), whole],
                [sys.executable, '-I', SAFARI, '--static', released],
                [maker, '--disc', disc, '--out', os.path.join(released, 'made')]):
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode:
            sys.exit('%s failed:\n%s' % (os.path.basename(cmd[2] if cmd[0] == sys.executable else cmd[0]), r.stdout))
    a = files(os.path.join(whole, 'battle-tower'), skip=('mod.json',))
    b = files(released, skip=('mod.json', 'Read me.txt', 'made/mod.json', 'made/tower_make_log.txt'))
    b = {k: v for k, v in b.items() if not k.startswith('make/')}
    b = {(k[5:] if k.startswith('made/') else k): v for k, v in b.items()}
    same = sorted(k for k in a if b.get(k) == a[k])
    differ = sorted(k for k in a if k in b and b[k] != a[k])
    only_a = sorted(k for k in a if k not in b)
    only_b = sorted(k for k in b if k not in a)
    print('%d files the same (of %d in the whole mod, mod.json left out)' % (len(same), len(a)))
    for k in same:
        if '#' in k:
            print('  same (made from the disc): %s %s' % (k, a[k][:16]))
    for title, rows in (('DIFFERENT', differ), ('only in the whole mod', only_a), ('only in the released mod', only_b)):
        for k in rows:
            print('  %s: %s' % (title, k))
    sys.exit(0 if not (differ or only_a or only_b) else 1)


main()
