"""Builds the example mod `story-slot-minigame` (the one-reel slot of the shared minigame screen, docs/modding/minigames.md) from the repository's own side-quest example: the guide of the side room offers a spin on talk.

  python -I tools/story/make_ask_mod.py --out <folder> [--disc <iso>]

The result: <folder>/mods/story-slot-minigame (a mod folder: mod.json ...). It holds game data made from the player's disc: keep <folder> under build\\.
Steps (the example's own header, tools/story/examples/side_quest.py, lists the same commands): extract the three rooms' script files, decompile
them, let the example generator write lab / side_room / annex, change the guide's talk so that she asks the mod's question
(examples/ask_person/patch_talk.py + its side_quest.lua, which adds the Lua function ask_person), pack the mod, check it.
A finished folder (<folder>/mods/story-slot-minigame/mod.json) is left as it is.
"""
import argparse
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DISC = ''


def run(args, cwd=REPO):
    r = subprocess.run([sys.executable, '-I'] + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout[-2000:] + r.stderr[-2000:])
        raise SystemExit('step failed: ' + ' '.join(args[:3]))
    return r.stdout


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--disc', default=DEFAULT_DISC)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    mod = os.path.join(out, 'mods', 'story-slot-minigame')
    if os.path.isfile(os.path.join(mod, 'mod.json')):
        print('already made:', mod)
        return 0
    work = os.path.join(out, 'work')
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    xs = os.path.join(HERE, 'xdscript.py')
    bins = os.path.join(work, 'bins')
    run([xs, 'extract', a.disc, bins])
    rooms = {'D1_labo_1F': 'lab_in', 'D1_garage_B1': 'garage_in', 'D3_ship_B1_1': 'ship_in'}
    for room, name in rooms.items():
        run([xs, 'decompile', os.path.join(bins, room + '.bin'), os.path.join(work, name + '.xds'), '--disc', a.disc])
    gen = os.path.join(work, 'gen')
    os.makedirs(gen)
    run([os.path.join(HERE, 'examples', 'side_quest.py'), os.path.join(work, 'lab_in.xds'), os.path.join(work, 'garage_in.xds'), gen,
         os.path.join(work, 'ship_in.xds')])
    ex = os.path.join(work, 'ex')
    shutil.copytree(os.path.join(HERE, 'examples', 'side_quest'), ex)
    shutil.copy(os.path.join(HERE, 'examples', 'minigame_slot', 'slot.luau'), os.path.join(ex, 'slot.luau'))
    run([os.path.join(HERE, 'examples', 'minigame_slot', 'patch_talk.py'), os.path.join(gen, 'side_room.xds')])
    os.makedirs(os.path.join(out, 'mods'), exist_ok=True)
    run([xs, 'mod', os.path.join(gen, 'lab.xds'), os.path.join(gen, 'side_room.xds'), os.path.join(gen, 'annex.xds'), '--out', mod,
         '--name', 'story-slot-minigame', '--disc', a.disc, '--lua', ex, '--objects', os.path.join(ex, 'objects'), '--data', os.path.join(ex, 'data')])
    run([os.path.join(HERE, 'examples', 'minigame_slot', 'make_pngs.py'), os.path.join(mod, 'minigame')])
    run([xs, 'check', mod])
    shutil.rmtree(work, ignore_errors=True)
    print('made:', mod)
    return 0


def main_with(argv):
    return main(argv)


if __name__ == '__main__':
    sys.exit(main())
