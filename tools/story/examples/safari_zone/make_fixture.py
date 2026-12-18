"""The Safari checks' mod (tests/checks/safari_*.txt: build/test_fixtures/mods/safari-zone) as a player gets it: the released part
(safari_zone.py --static) and the rooms' scripts made by the mod's make script (mod_make_script runs make/make.luau, into made/).

  python -I tools/story/examples/safari_zone/make_fixture.py <disc> <mod_make_script program> [<mod folder>]

The default folder is the main checkout's build/test_fixtures/mods/safari-zone. Its made/ holds game data (scripts from the disc):
it stays under build/. Also <mod folder>-unmade/safari-zone: the released part alone (tests/checks/safari_zone_unmade.txt: on, never made)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
MAIN = REPO
disc, maker = sys.argv[1:3]
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(MAIN, 'build', 'test_fixtures', 'mods', 'safari-zone')
for cmd in ([sys.executable, '-I', os.path.join(HERE, '..', 'safari_zone.py'), '--static', out], [maker, '--disc', disc, '--out', os.path.join(out, 'made')]):
    r = subprocess.run(cmd)
    if r.returncode:
        sys.exit('failed: ' + ' '.join(cmd))
unmade = os.path.join(out + '-unmade', 'safari-zone')
r = subprocess.run([sys.executable, '-I', os.path.join(HERE, '..', 'safari_zone.py'), '--static', unmade])
if r.returncode:
    sys.exit('failed: the unmade copy')
print('wrote', out, 'and', unmade)
