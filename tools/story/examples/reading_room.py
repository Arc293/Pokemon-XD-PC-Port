"""Example map: "The Reading Room", a NEW building in Agate Village with a floor plan of its own, made only from the game's own pieces
(no game data is in this repo).

What it is
  - room.json (the room recipe, tools/story/examples/reading_room/room.json) gives the room its own shape: a hall and a reading alcove
    behind it (a T-shaped plan; docs/modding/room-format.md "A room of its own shape"). Floor, walls and wall tops are drawn with the look of
    Agate houses' own meshes (M3_houseA_1F's parquet and wall edge, M3_houseD_1F's plaster wall), read from the player's disc. Furniture
    comes from Agate houses too (bookcases, reading table and chairs, rug, sofa, flower table, a plant, the librarian's desk, windows with
    light falling in), each with a collision box;
  - the base room (M3_houseA_1F, Agate's small house) still gives the light, camera, text, script and the exit, which the recipe moves into
    the new room's door;
  - objects/reading_room.json: a person (the librarian, one line of text), a chest, the house's music;
  - objects/M3_out.json + a few lines in the town's script + rooms/M3_out/room.json: a door on a house in Agate Village (a door piece of
    another house) with a zone in front of it that sends the hero into the room; the room's exit brings him back out in front of that door.

The script reads the player's disc and writes a mod folder; nothing of the game is kept in this repo (only this recipe + script).

  python -I tools/story/examples/reading_room.py <disc> <scratch folder> <mods folder>

It runs tools/story/xdscript.py itself (extract, decompile, then `mod`), edits the decompiled copies of M3_out and M3_houseA_1F, and copies the
files of tools/story/examples/reading_room/ (room recipe, objects) into <mods folder>/reading-room. All the words are this example's own.
(reading_room/make_parts.py is the separate example of models of your own, docs/modding/room-format.md "Your own models".)"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XDSCRIPT = os.path.join(HERE, '..', 'xdscript.py')
FILES = os.path.join(HERE, 'reading_room')


TOWN_FUNC = '''
; --- added by the example: the door of the Reading Room (an area zone of objects/M3_out.json) ---
func reading_door_watch
    reserve 0
    zone @reading_door                ; the port answers: 1 when the hero stands inside the zone
    load reg[0]
    push.int 0
    expr gt
    jz rd_done
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 0                        ; entrance 0 of the new room
    floor @reading_room               ; the room's floor number (the game fills it in when mods load)
    loadref preset[38]
    method Floor.link_16
    pop 3
  rd_done:
    cleartop 0
    return
'''

ROOM_TEXTS = '''
newroom reading_room                  ; a NEW room: a copy of the small house, with the recipe rooms/reading_room/room.json
; --- added by the example ---
text @librarian_line "{07 00}Welcome to the Reading Room!{00}Take your time. Everything here is free.{02}"
person @librarian
'''

ROOM_FUNC = '''
func librarian_talk
    reserve 0
    push.int @librarian_line          ; the house's own way to speak (preset 40 of the lab script is not here)
    push.int 1
    loadref arg[1]
    method People.speakStart_49
    pop 3
    cleartop 0
    return
'''


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit('the decompiled script does not hold %r exactly once (%d times): is this the right disc?' % (old, text.count(old)))
    return text.replace(old, new)


def run(*args):
    r = subprocess.run([sys.executable, '-I', XDSCRIPT] + list(args))
    if r.returncode:
        sys.exit('xdscript.py %s failed' % args[0])


def main():
    disc, scratch, mods = sys.argv[1:4]
    bins = os.path.join(scratch, 'bins')
    out = os.path.join(scratch, 'out')
    os.makedirs(out, exist_ok=True)
    if not os.path.exists(os.path.join(bins, 'M3_out.bin')):
        run('extract', disc, bins)
    for name in ('M3_out', 'M3_houseA_1F'):
        run('decompile', os.path.join(bins, name + '.bin'), os.path.join(scratch, name + '.xds'), '--disc', disc)

    t = open(os.path.join(scratch, 'M3_out.xds'), encoding='utf-8').read()
    t = once(t, '    method Hero.moveMain  ; Hero.moveMain(preset43)\n    pop 1\n',
             '    method Hero.moveMain  ; Hero.moveMain(preset43)\n    pop 1\n    call reading_door_watch\n')
    t = t.rstrip('\n') + '\n' + TOWN_FUNC
    open(os.path.join(out, 'town.xds'), 'w', encoding='utf-8', newline='\n').write(t)

    r = open(os.path.join(scratch, 'M3_houseA_1F.xds'), encoding='utf-8').read()
    r = once(r, '\nfunc preprocess', ROOM_TEXTS + '\nfunc preprocess')
    r = r.rstrip('\n') + '\n' + ROOM_FUNC
    open(os.path.join(out, 'reading_room.xds'), 'w', encoding='utf-8', newline='\n').write(r)

    mod = os.path.join(mods, 'reading-room')
    shutil.rmtree(mod, ignore_errors=True)
    run('mod', os.path.join(out, 'town.xds'), os.path.join(out, 'reading_room.xds'), '--out', mod, '--name', 'reading-room', '--disc', disc,
        '--objects', os.path.join(FILES, 'objects'))

    shutil.copy(os.path.join(FILES, 'room.json'), os.path.join(mod, 'rooms', 'reading_room', 'room.json'))

    os.makedirs(os.path.join(mod, 'rooms', 'M3_out'), exist_ok=True)
    shutil.copy(os.path.join(FILES, 'rooms', 'M3_out', 'room.json'), os.path.join(mod, 'rooms', 'M3_out', 'room.json'))
    print('wrote', mod)


main()
