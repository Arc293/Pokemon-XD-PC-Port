"""Builds the check mod `story-slot-made` : the one-reel slot (make_minigame_mod.py) with its frame picture and a Pokemon face written by a make script into made/ instead of lying in the minigame/ folder.

  python -I tools/story/make_minigame_made_mod.py --out <folder> [--disc <iso>]

The result: <folder>/mods/story-slot-made. It holds no game pictures (the script cuts the face at install, into made/, which is not part of the mod).
"""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_minigame_mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--disc', default=make_minigame_mod.DEFAULT_DISC)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    mod = os.path.join(out, 'mods', 'story-slot-made')
    if os.path.isfile(os.path.join(mod, 'mod.json')):
        print('already made:', mod)
        return 0
    base = os.path.join(out, 'base')
    if make_minigame_mod.main_with(['--out', base, '--disc', a.disc]) != 0:
        return 1
    shutil.move(os.path.join(base, 'mods', 'story-slot-minigame'), mod)
    shutil.rmtree(base, ignore_errors=True)
    os.remove(os.path.join(mod, 'minigame', 'frame.png'))
    os.makedirs(os.path.join(mod, 'make'), exist_ok=True)
    shutil.copy(os.path.join(HERE, 'examples', 'minigame_slot', 'made_make.luau'), os.path.join(mod, 'make', 'make.luau'))
    path = os.path.join(mod, 'mod.json')
    with open(path, encoding='utf-8') as f:
        m = json.load(f)
    m['id'] = 'story-slot-made'
    m['name'] = 'Slot with made pictures'
    m['make'] = {'label': 'Make the slot pictures', 'provides': 'Slot: its pictures', 'script': 'make/make.luau', 'make_api': 5,
                 'needs_game_disc': True, 'needs_plain_game_disc': True, 'required': True}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(m, f, indent=2)
    print('made:', mod)
    return 0


if __name__ == '__main__':
    sys.exit(main())
