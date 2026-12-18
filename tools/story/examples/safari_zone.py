"""Example building: the SAFARI ZONE (docs/modding/safari-zone.md): a place of its own on the world map, a gate house with a desk clerk (the fee
buys SAFARI BALLS and steps), and a big outdoor field with four patches of tall grass where a step can start a Safari battle (BALL / BAIT /
ROCK / RUN, your own Pokemon not shown: the port's safari_battle call). The whole visit is scripts/safari_zone.luau; the rooms are built from
the game's own pieces by the room tool (safari_zone/rooms/*.json; make_recipes.py writes them). Nothing of the game is in this repo.

  python -I tools/story/examples/safari_zone.py <disc> <scratch folder> <mods folder>     the whole mod (a test or a mod maker's copy)
  python -I tools/story/examples/safari_zone.py --static <mod folder>                       the part that ships (no disc needed)

The released mod (tools/mods/safari-zone, Extras/Mods/safari-zone) is the second: everything that is the mod's own (Luau, the rooms'
recipes, people, data, its own models). The rest, the rooms' scripts made from the disc's script of a house in Agate and the lobby's
words, is built on the player's PC by the mod's make script (tools/mods/safari-zone/make/make.luau, run safely by the port's
mod_make_script; no program is in the mod) from make/<room>.plan, into the mod's made/ folder. That writes exactly what the first form
writes there (safari_zone/compare_make.py checks it).

Rooms:  safari_gate  (world map -> gate house: the desk clerk; the back door leads into the field)
        safari_field (the field: every frame the room's script asks the mod whether a battle was queued or the visit is over)"""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XDSCRIPT = os.path.join(HERE, '..', 'xdscript.py')
FILES = os.path.join(HERE, 'safari_zone')
RELEASED = os.path.join(HERE, '..', '..', 'mods', 'safari-zone')
sys.path.insert(0, HERE)
from plan_common import OWN_SENTINEL, plan_ops

ORDER = ['safari_field', 'safari_gate', 'safari_plaza', 'safari_wilds', 'safari_icecave']

ROOMS = {
    'safari_gate': ('M3_pc_1F', [
        ('desk_clerk', 'desk_line', '{07 00}Welcome to the Safari Zone!{02}', 30),
        ('guide', 'guide_line', '{07 00}I look after the visitors.{02}', 0),
        ('records', 'records_line', '{07 00}I keep the records of your catches.{02}', 0),
    ]),
    'safari_field': ('M1_gym_B1', []),
    'safari_plaza': ('D2_out', []),
    'safari_wilds': ('D7_out', []),
    'safari_icecave': ('esaba_C', []),
}


NL = chr(10)


def warp_on(answer_is, room, entrance, label, done):
    """Room-script lines: when reg[0] (a Luau story function's answer) is `answer_is`, warp to `room`'s `entrance` (Floor.link_16)
    and jump to `done`; else go on at `label`."""
    return NL.join([
        '    load reg[0]', '    push.int %d' % answer_is, '    expr eq', '    jz %s' % label,
        '    push.int %d' % entrance, '    floor @%s' % room, '    loadref preset[38]', '    method Floor.link_16', '    pop 3',
        '    jmp %s' % done, '  %s:' % label, ''])


LUA_AFTER_TALK = {

    'desk_clerk': ('    lua "safari_desk" 0' + NL + '    lua "safari_desk_go" 0' + NL +
                   warp_on(1, 'safari_field', 0, 'desk_stay', 'desk_done') + '  desk_done:' + NL),
    'guide': '    lua "safari_rules" 0' + NL,
    'records': '    lua "safari_records" 0' + NL,
}



FIELD_WATCH = '''
func safari_watch
    reserve 0
    lua "safari_poll" 0
    load reg[0]
    push.int 3
    expr eq
    jz sw_not3
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 0
    floor @safari_wilds
    loadref preset[38]
    method Floor.link_16
    pop 3
    jmp sw_done
  sw_not3:
    load reg[0]
    push.int 4
    expr eq
    jz sw_not4
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 3
    floor @safari_field
    loadref preset[38]
    method Floor.link_16
    pop 3
    jmp sw_done
  sw_not4:
    load reg[0]
    push.int 5
    expr eq
    jz sw_not5
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 0
    floor @safari_icecave
    loadref preset[38]
    method Floor.link_16
    pop 3
    jmp sw_done
  sw_not5:
    load reg[0]
    push.int 2
    expr eq
    jz sw_done
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 1
    floor @safari_gate
    loadref preset[38]
    method Floor.link_16
    pop 3
  sw_done:
    cleartop 0
    return
'''


FIELD_ROOMS = ('safari_field', 'safari_wilds', 'safari_icecave')


def room_parts(room, people, own):
    """(the `text @..` / `person @..` lines the room's script gets, the lines after its preprocess's first instruction, the new functions,
    the lines put right after the field's own hero move)"""
    head = 'newroom %s\n; --- added by the example ---\n' % room
    funcs = ''
    reach = ''
    for i, (person, line, words, distance) in enumerate(people):
        if distance:
            reach += '    push.int %d\n    load preset[%d]\n    method People.setTalkDistance\n    pop 2\n' % (distance, 128 + own + i)
        head += 'text @%s "%s"\nperson @%s\n' % (line, words, person)
        funcs += '''
func %s_talk
    reserve 0
    push.int @%s
    push.int 1
    loadref arg[1]
    method People.speakStart_49
    pop 3
%s    cleartop 0
    return
''' % (person, line, LUA_AFTER_TALK.get(person, ''))
    after_move = ''
    if room in FIELD_ROOMS:
        after_move = '    call safari_watch\n'
        funcs += FIELD_WATCH
    return head, reach, funcs, after_move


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
    if not os.path.exists(os.path.join(bins, 'M3_houseA_1F.bin')):
        run('extract', disc, bins)
    run('decompile', os.path.join(bins, 'M3_houseA_1F.bin'), os.path.join(scratch, 'M3_houseA_1F.xds'), '--disc', disc)
    house = open(os.path.join(scratch, 'M3_houseA_1F.xds'), encoding='utf-8').read()

    own = sum(1 for l in house.splitlines() if l.startswith('people ') and ' = (' in l)
    scripts = []
    for room, (base, people) in ROOMS.items():
        head, reach, funcs, after_move = room_parts(room, people, own)
        t = once(house, '\nfunc preprocess\n    reserve 0\n', '\n' + head + '\nfunc preprocess\n    reserve 0\n' + reach)
        if after_move:
            t = once(t, '    method Hero.moveMain  ; Hero.moveMain(arg-1)\n    pop 1\n', '    method Hero.moveMain  ; Hero.moveMain(arg-1)\n    pop 1\n' + after_move)
        t = t.rstrip('\n') + '\n' + funcs
        path = os.path.join(out, room + '.xds')
        open(path, 'w', encoding='utf-8', newline='\n').write(t)
        scripts.append(path)
    mod = os.path.join(mods, 'safari-zone')
    shutil.rmtree(mod, ignore_errors=True)
    run('mod', *scripts, '--out', mod, '--name', 'safari-zone', '--disc', disc, '--objects', os.path.join(FILES, 'objects'),
        '--lua', os.path.join(FILES, 'scripts'))
    write_story_rooms(mod)
    write_own_files(mod)
    print('wrote', mod)


def write_story_rooms(mod):
    """data/story_rooms.json: the rooms copy Mt. Battle's floors (their light, camera, music and exits) and others, not the house the
    script came from: the script and text entries (#1, #2) sit at the same places in those archives. The rooms' numbers follow ORDER:
    the first version's two rooms keep theirs (a save made in them still loads), the entrance comes after."""
    d = {'add': {'floors': {k: {'copy': ROOMS[k][0]} for k in ORDER}}}

    with open(os.path.join(mod, 'data', 'story_rooms.json'), 'w', newline='\r\n') as f:
        json.dump(d, f, indent=1)


def write_own_files(mod):
    """The mod's own files besides the rooms' scripts: data, recipes, its own models."""
    for name in sorted(os.listdir(os.path.join(FILES, 'data'))):
        shutil.copy(os.path.join(FILES, 'data', name), os.path.join(mod, 'data', name))
    for room in list(ROOMS):
        os.makedirs(os.path.join(mod, 'rooms', room), exist_ok=True)
        shutil.copy(os.path.join(FILES, 'rooms', room + '.json'), os.path.join(mod, 'rooms', room, 'room.json'))

    r = subprocess.run([sys.executable, '-I', os.path.join(FILES, 'make_recipes.py'), '--parts', os.path.join(mod, 'rooms')])
    if r.returncode:
        sys.exit('make_recipes.py --parts failed')

    marker = sys.argv[sys.argv.index('--marker') + 1] if '--marker' in sys.argv else 'hut'
    r = subprocess.run([sys.executable, '-I', os.path.join(FILES, 'make_marker.py'), os.path.join(mod, 'rooms', 'safari_plaza', 'marker', 'safari.glb'), marker])
    if r.returncode:
        sys.exit('make_marker.py failed')

    for room in ('safari_plaza', 'safari_gate', 'safari_field', 'safari_wilds'):
        r = subprocess.run([sys.executable, '-I', os.path.join(FILES, 'make_marker.py'), os.path.join(mod, 'rooms', room, 'parts', 'ball.glb'), 'ball'])
        if r.returncode:
            sys.exit('make_marker.py failed')


def write_plan(path, room, people):
    """make/<room>.plan: what the make script adds to a room's script, with no game data in it: the words, the people (in table order),
    the instructions after the script's `preprocess` start (reach), the new functions, and the lines put after the field's hero move."""
    import re
    head, reach, funcs, after_move = room_parts(room, people, OWN_SENTINEL)
    lines = ['plan 1']
    for l in head.splitlines():
        m = re.fullmatch(r'text @(\w+) "(.*)"', l)
        if m:
            lines.append('text %s %s' % (m.group(1), m.group(2)))
        elif l.startswith('person @'):
            lines.append('person ' + l[8:])
    lines.append('reach')
    lines += plan_ops(reach)
    lines.append('funcs')
    lines += plan_ops(funcs)
    if after_move:
        lines.append('after_move')
        lines += plan_ops(after_move)
    lines.append('end')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def write_static(mod):

    """The released mod without the rooms' scripts (no disc needed): what xdscript.py's `mod` writes besides them (objects, the Luau file,
    data/story_rooms.json; the same JSON layout), the rest as main() writes it, and the released mod.json and Read me."""
    sys.path.insert(0, os.path.join(HERE, '..'))
    import objects_check
    shutil.rmtree(mod, ignore_errors=True)
    os.makedirs(os.path.join(mod, 'objects'))
    for fn in sorted(os.listdir(os.path.join(FILES, 'objects'))):
        if not fn.lower().endswith('.json'):
            continue
        doc, problems = objects_check.load(os.path.join(FILES, 'objects', fn), False, None, None)
        if problems:
            sys.exit('error: %s: %s' % (fn, '; '.join(problems)))
        with open(os.path.join(mod, 'objects', fn), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(doc, f, indent=2)
            f.write('\n')
    os.makedirs(os.path.join(mod, 'scripts'))
    for fn in sorted(os.listdir(os.path.join(FILES, 'scripts'))):
        if fn.lower().endswith(('.lua', '.luau')):
            shutil.copyfile(os.path.join(FILES, 'scripts', fn), os.path.join(mod, 'scripts', fn))
    os.makedirs(os.path.join(mod, 'data'))
    write_story_rooms(mod)
    write_own_files(mod)
    os.makedirs(os.path.join(mod, 'minigame'))
    for asset in ('whistle.wav', 'timeout.png', 'empty.png', 'safari.png'):
        shutil.copyfile(os.path.join(RELEASED, 'minigame', asset), os.path.join(mod, 'minigame', asset))
    os.makedirs(os.path.join(mod, 'make'))
    for room, (base, people) in ROOMS.items():
        write_plan(os.path.join(mod, 'make', room + '.plan'), room, people)
    for fn in ('mod.json', 'Read me.txt', 'CHANGES.txt'):
        shutil.copyfile(os.path.join(RELEASED, fn), os.path.join(mod, fn))
    shutil.copyfile(os.path.join(RELEASED, 'make', 'make.luau'), os.path.join(mod, 'make', 'make.luau'))
    print('wrote', mod, "(the released part: the rooms' scripts are built by the mod's make script, make/make.luau)")


if sys.argv[1:2] == ['--static']:
    write_static(sys.argv[2])
else:
    main()
