"""Makes a TEST copy of this example mod from the player's own disc (for tests/checks/additive_room.txt).

  python -I tools/examples/additive_room/make_fixture.py --out <folder> [--disc <iso>]

<folder>/ becomes the mod folder (mod.json ...): this example plus models/host.pkx, which is the model of another person of the game (a sailor) taken
from the disc so the host looks different from everybody who uses person row 205 (a hunter). It holds game data: keep <folder> under build/
A real mod makes its own model instead (docs/modding/characters-and-models.md)."""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
DEFAULT_DISC = ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--disc', default=DEFAULT_DISC)
    a = ap.parse_args()
    if os.path.isfile(os.path.join(a.out, 'models', 'host.pkx')):
        print('already made:', a.out)
        return 0
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    shutil.copytree(HERE, a.out, ignore=shutil.ignore_patterns('make_fixture.py', '__pycache__', 'README.txt'))
    os.makedirs(os.path.join(a.out, 'models'), exist_ok=True)
    tool = os.path.join(REPO, 'tools', 'model_convert', 'gltf_to_pkx.py')
    r = subprocess.run([sys.executable, '-I', tool, 'extract', a.disc, 'people_archive.fsys', '176', os.path.join(a.out, 'models', 'host.pkx')],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout + r.stderr)
        return 1
    print('made', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
