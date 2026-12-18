"""Preview pictures of the room pieces of the player's disc, for an editor that lets an author pick pieces (docs/modding/room-format.md "Piece previews").

For each piece (a joint tree of a room of the disc: ROOM:MODEL:JOINT) this builds a tiny mod with ONE new room (a copy of a small house with its
own furniture hidden) that holds only that piece, starts the game's executable off screen and muted with its own folders, warps into that room and takes
a picture with the photo mode (a free camera, no menus). The result is one PNG per piece plus previews.json:

  { "format": "xd-room-previews", "version": 1, "pieces": [ { "from": "M1_pc_1F", "model": 0, "joint": 66, "png": "M1_pc_1F_m0_j66.png",
                                                               "size": [18.5, 10.0, 18.5] } ] }      (width x, height y, depth z in game units)

The pictures are game art made from the player's disc: they stay on the player's PC (build folder); never commit or publish them.

  python -I tools/rooms/piece_previews.py --disc <iso> --exe <xd.exe> --room-build <xd_room_build.exe> --out <folder> M1_pc_1F:0:66 M1_pc_1F:0:19 ...

One run of the game per piece (about a minute and a half each on a quiet PC). Every run has its own card, settings and cache folders (never the
player's), is muted and off screen, and takes nothing from the player's saves."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools'))
import added_rows_test as art

BASE = 'M3_houseA_1F'


def recipe(piece, size=None):
    src, model, joint = piece
    r = {'format': 'xd-room', 'version': 1, 'name': 'preview', 'base': BASE,
         'hide': [{'model': 0, 'joint': 0, 'children': True}, {'model': 1, 'joint': 0, 'children': True}],
         'pieces': [{'from': src, 'model': model, 'joint': joint, 'at': [0, 0, 10], 'collide': 'box' if size is None else 'none'}],
         'entrances': [{'x': 0, 'y': 0, 'z': 26, 'angle': 180}] * 3}
    return r


def measure(room_build, disc, work, piece):
    """the piece's size (x, y, z) from the box the room builder makes round it"""
    f = os.path.join(work, 'measure.json')
    json.dump(recipe(piece), open(f, 'w'))
    out = subprocess.run([room_build, disc, f], capture_output=True, text=True).stdout
    m = re.search(r'a box ([0-9.]+) x ([0-9.]+) around \([-0-9.]+, [-0-9.]+\), ([0-9.]+) high', out)
    if not m:
        return None, out
    return (float(m.group(1)), float(m.group(3)), float(m.group(2))), out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--disc', required=True)
    ap.add_argument('--exe', required=True)
    ap.add_argument('--room-build', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--frame', type=int, default=5900, help='game frame the picture is taken at')
    ap.add_argument('pieces', nargs='+', help='ROOM:MODEL:JOINT')
    a = ap.parse_args()
    art.DISC = a.disc
    os.makedirs(a.out, exist_ok=True)
    work = os.path.join(a.out, 'work')
    os.makedirs(work, exist_ok=True)
    catalogue = {'format': 'xd-room-previews', 'version': 1, 'pieces': []}
    for spec in a.pieces:
        room, model, joint = spec.split(':')
        piece = (room, int(model), int(joint))
        name = '%s_m%d_j%d' % piece
        size, log = measure(a.room_build, a.disc, work, piece)
        entry = {'from': room, 'model': int(model), 'joint': int(joint)}
        if size is None:
            entry['problem'] = 'the piece could not be placed: ' + log.strip().replace('\n', ' ')[:300]
            catalogue['pieces'].append(entry)
            print(name, 'FAILED', entry['problem'])
            continue
        entry['size'] = [round(v, 1) for v in size]
        mod = os.path.join(work, name, 'preview-' + name)
        shutil.rmtree(os.path.dirname(mod), ignore_errors=True)
        os.makedirs(os.path.join(mod, 'data'))
        os.makedirs(os.path.join(mod, 'rooms', 'preview'))
        json.dump({'id': 'preview-' + name, 'name': 'preview', 'version': '1.0', 'author': 'previews', 'description': 'piece preview', 'game': 'GXXE01',
                   'applies': 'new_playthrough'}, open(os.path.join(mod, 'mod.json'), 'w'), indent=1)
        json.dump({'add': {'floors': {'preview': {'copy': BASE}}}}, open(os.path.join(mod, 'data', 'story_rooms.json'), 'w'), indent=1)
        json.dump(recipe(piece, size), open(os.path.join(mod, 'rooms', 'preview', 'room.json'), 'w'), indent=1)
        shots = os.path.join(work, name, 'shots')
        os.makedirs(shots, exist_ok=True)

        big = max(size)
        back = 20 + big * 1.6
        up = 8 + big * 0.8
        script = '%d:wait 3;hide2d on;turn 0 -18;move 0 %.1f %.1f;wait 3;shot %s;exit' % (a.frame, up, back, name)
        args = argparse.Namespace(exe=a.exe, out=work)
        pairs = ['SDL_AUDIODRIVER=dummy', 'SDL_AUDIO_DRIVER=dummy', 'XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0', 'XD_INPUT_CLOCK=frames',
                 'XD_INPUT_SCRIPT=%s,%d:exit' % (art.NEWGAME_INPUT, a.frame + 400), 'XD_DEV_ACTIONS=5500:warp 4002 0', 'XD_PHOTO_SCRIPT=' + script, 'XD_PHOTO_DIR=' + shots]
        run_dir = os.path.join(work, name, 'run')
        shutil.rmtree(run_dir, ignore_errors=True)
        os.makedirs(run_dir)
        code, err = art.run_game(args, run_dir, name, [mod], pairs, timeout=900)
        png = os.path.join(shots, name + '.png')
        if os.path.exists(png):
            shutil.copy(png, os.path.join(a.out, name + '.png'))
            entry['png'] = name + '.png'
            print(name, 'ok', entry['size'])
        else:
            entry['problem'] = 'no picture was taken (exit %s)' % code
            print(name, 'FAILED', entry['problem'])
        catalogue['pieces'].append(entry)
        json.dump(catalogue, open(os.path.join(a.out, 'previews.json'), 'w'), indent=1)
    print('wrote', os.path.join(a.out, 'previews.json'))


main()
