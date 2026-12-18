"""Example building: the BATTLE TOWER (docs/design/3-battle-frontier.md), with its first challenge: Singles at level 50 with three of
your own Pokemon, streaks of seven trainers per round on the tower's own battle stage, records told by the desk clerk, Battle Points
every seven wins (battle_tower/scripts/battle_tower.luau: the whole loop; battle_tower/data/tower_battles.json: the battle floor that
shows tower_stage, the trainers and their battle rows). Rental challenges: three borrowed from six the tower offers.
Every room has a floor plan of its own (docs/modding/room-format.md "A room of its own shape") built from the game's own pieces, blending
Mt. Battle's reception and rest rooms (D2_pc_1F, D2_rest_1: sandstone tiles, green panels, counters, terminal, healing machine, gate) with
Realgam Tower's lobby (D4_tower_1F_1: marble checker floor, carved white walls, desk, statues and fountains, lamps, chairs, rugs, paintings).
Nothing of the game is in this repo: the pieces are read from the player's disc when the game starts.

  python -I tools/story/examples/battle_tower.py <disc> <scratch folder> <mods folder> [--marker spire|crown|obelisk] [--climb stairs|door]
  python -I tools/story/examples/battle_tower.py --static <mod folder>      the part that ships (no disc, no game data; tools/mods/battle-tower)

Getting there: the tower is a place of its own on the world map ("BATTLE TOWER", next to Mt. Battle: the lobby recipe's "world_map"),
which takes the hero to the lobby's front door. Its marker on the map is a model of its own (battle_tower/make_marker.py: original
geometry and colours, written into the mod as rooms/tower_lobby/marker/tower.glb; --marker picks the design, spire by default) on the game's own
marker base, with the game's own motions. The rooms are joined by their doors (the recipes' doors with "to"):
  world map <-> lobby front door;  lobby gate <-> waiting room front door;  waiting room gate <-> battle hall front door.
Rooms:
  tower_lobby  the lobby: the challenge desk (desk clerk: Start / Continue a challenge, Records, Rules; the team is arranged at the
               game's own PC, which the desk opens; after a save the hero is sent to the waiting room), the prize counter (prize clerk: a shop for Battle Points), a gate at the back
  tower_wait   the waiting room between battles: healing machine, PC, chairs, an attendant by the gate (says which battle is next)
  tower_floor  the battle hall: the opponent stands on the court (a different trainer look and class every battle: 16 people, one per look,
               and the Tower's boss for battles 21 and 49, all hidden; the room's script shows the one tower_look names), talk to him and the battle starts (saved first: a reset counts it as lost);
               after a win: Continue (waiting room) / Save and quit (lobby; the streak waits) / Give up
  tower_stage  the battle stage: what the battle itself shows behind the Pokemon (the mod's battle floor row names this room)

The rooms' scripts are the small Agate house's script (a plain room) with one line of text per person; their floors copy Mt. Battle's
rooms (light, camera, music); their doors lead where the recipes say. Off (mod not on): none of this exists, the world map is the game's own."""
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
XDSCRIPT = os.path.join(HERE, '..', 'xdscript.py')
FILES = os.path.join(HERE, 'battle_tower')
sys.path.insert(0, FILES)
import climb



FOES = 17
FOE_LINE = '{07 00}So you are the challenger.{00}Let us battle!{02}'
BOSS_LINE = '{07 00}So you made it this far.{00}Show me everything you have learned!{02}'



ROOMS = {
    'tower_lobby': ('D2_pc_1F', [
        ('desk_clerk', 'desk_line', '{07 00}Welcome to the Battle Tower!{02}', 19),
        ('prize_clerk', 'prize_line', '{07 00}This is the prize counter.{00}Battle Points can be exchanged here.{02}', 18),
        ('hooh_man', 'hooh_before', "{07 00}Hohoho! If you can win 100 battles{00}in a row here, I'll have a special{00}prize for you!{02}", 0),
    ]),
    'tower_wait': ('D2_rest_1', [
        ('attendant', 'attendant_line', '{07 00}Your next opponent is waiting.{00}Rest as long as you like.{02}', 0),
    ]),
    'tower_floor': ('D4_tower_1F_1', [
        ('referee', 'referee_line', '{07 00}This is the battle hall.{00}Your opponent waits on the court.{02}', 0),
    ] + [('foe_%d' % i, 'foe_%d_line' % i, BOSS_LINE if i == FOES else FOE_LINE, 14) for i in range(1, FOES + 1)]),
}




HOOH_TEXTS = [
    ('hooh_offer', "{07 00}Oh, my! 100 wins in a row!{00}I've never seen anything like it!{03}{07 00}As promised, here is my special prize.{00}"
                   "Please take good care of it!{02}"),
    ('hooh_got', 'Obtained the HO-OH!{02}'),
    ('hooh_got_pc', 'Obtained the HO-OH!{00}The HO-OH was transferred to the{00}PC Storage System.{02}'),
    ('hooh_full', "{07 00}Oh, my! Both your party and the PC{00}Storage System are full!{03}{07 00}Come back when you have room.{02}"),
    ('hooh_after', "{07 00}Thank you for showing me such{00}wonderful battles! Take good care{00}of that HO-OH!{02}"),
]


def speak(line, label=None):
    return ('    push.int @%s\n    push.int 1\n    loadref arg[1]\n    method People.speakStart_49\n    pop 3\n' % line)


def hooh_talk():
    """The old man's talk function body: which line by tower_hooh_state (0 not yet, 1 now, 2 given), the gift by tower_hooh_give
    (1 party, 2 PC, 3 no room)."""
    def on(value, label, body, done):
        return ('    load reg[0]\n    push.int %d\n    expr eq\n    jz %s\n' % (value, label)) + body + ('    jmp %s\n  %s:\n' % (done, label))
    give = (speak('hooh_offer') + '    lua "tower_hooh_give" 0\n' + on(1, 'hg1', speak('hooh_got'), 'hgdone') +
            on(2, 'hg2', speak('hooh_got_pc'), 'hgdone') + speak('hooh_full') + '  hgdone:\n')
    return ('    lua "tower_hooh_state" 0\n' + on(0, 'hs0', speak('hooh_before'), 'hsdone') + on(1, 'hs1', give, 'hsdone') +
            speak('hooh_after') + '  hsdone:\n')


NL = chr(10)


def warp_on(answer_is, room, entrance, label, done):
    """Room-script lines: when reg[0] (a Luau story function's answer) is `answer_is`, warp to `room`'s `entrance` (Floor.link_16)
    and jump to `done`; else go on at `label`."""
    return NL.join([
        '    load reg[0]', '    push.int %d' % answer_is, '    expr eq', '    jz %s' % label,
        '    push.int %d' % entrance, '    floor @%s' % room, '    loadref preset[38]', '    method Floor.link_16', '    pop 3',
        '    jmp %s' % done, '  %s:' % label, ''])




LUA_AFTER_TALK = {



    'desk_clerk': ('    lua "tower_desk" 0' + NL + '  desk_again:' + NL + '    lua "tower_desk_go" 0' + NL +
                   NL.join(['    load reg[0]', '    push.int 3', '    expr eq', '    jz desk_no_pc',
                            '    push.int 913', '    loadref preset[38]', '    method Floor.push_26', '    pop 2',
                            '    lua "tower_team" 0', '    jmp desk_again', '  desk_no_pc:', '']) +
                   warp_on(1, 'tower_wait', 2, 'desk_stay', 'desk_done') + '  desk_done:' + NL),
    'prize_clerk': '    lua "tower_prizes" 0' + NL,
    'attendant': '    lua "tower_attendant" 0' + NL,

    'foe': ('    lua "tower_battle" 0' + NL + '    lua "tower_after" 0' + NL + '    lua "tower_finish" 0' + NL +
                 warp_on(1, 'tower_wait', 2, 'after_wait', 'after_done') + warp_on(2, 'tower_lobby', 1, 'after_lobby', 'after_done') +
                 '  after_done:' + NL),
}





CLIMB = 'stairs'


def after_talk(person):
    """The Lua part of a person's talk function; a foe's labels get its own number (one function per foe)."""
    if not person.startswith('foe_'):
        return LUA_AFTER_TALK.get(person, '')
    text = LUA_AFTER_TALK['foe']
    won = climb.after_win(CLIMB, person)
    if won is not None:
        text = text.replace(warp_on(1, 'tower_wait', 2, 'after_wait', 'after_done'),
                            NL.join(['    load reg[0]', '    push.int 1', '    expr eq', '    jz after_wait', '']) + won +
                            '    jmp after_done' + NL + '  after_wait:' + NL)
    for label in ('after_wait', 'after_lobby', 'after_done'):
        text = text.replace(label, label + '_' + person)
    return text


def room_parts(room, people, own):
    """(the `text @..` / `person @..` lines the room's script gets, the lines after its preprocess's first instruction, the new functions)"""
    head = 'newroom %s\n; --- added by the example ---\n' % room
    funcs = ''
    reach = ''
    for i, (person, line, words, distance) in enumerate(people):
        if distance:
            reach += '    push.int %d\n    load preset[%d]\n    method People.setTalkDistance\n    pop 2\n' % (distance, 128 + own + i)
        head += 'text @%s "%s"\nperson @%s\n' % (line, words, person)
        if person == 'hooh_man':
            head += ''.join('text @%s "%s"\n' % t for t in HOOH_TEXTS)
            funcs += '\nfunc hooh_man_talk\n    reserve 0\n' + hooh_talk() + '    cleartop 0\n    return\n'
            continue
        body = speak(line) + after_talk(person)
        if person.startswith('foe_'):
            body = climb.foe_talk(CLIMB, person, body)
        funcs += NL + 'func %s_talk' % person + NL + '    reserve 0' + NL + body + '    cleartop 0' + NL + '    return' + NL
    if room == 'tower_floor':

        reach += '    lua "tower_look" 0' + NL
        for i in range(1, FOES + 1):
            reach += NL.join(['    load reg[0]', '    push.int %d' % i, '    expr eq', '    jz foe_hidden_%d' % i,
                              '    push.int 1', '    load preset[%d]' % (128 + own + i), '    method People.setDisp', '    pop 2',
                              '  foe_hidden_%d:' % i, ''])
    head += climb.texts(CLIMB, room)
    reach, funcs = climb.script(CLIMB, room, reach, funcs, 128 + own)
    return head, reach, funcs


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
    marker = 'spire'
    if '--marker' in sys.argv:
        marker = sys.argv[sys.argv.index('--marker') + 1]
    global CLIMB
    if '--climb' in sys.argv:
        CLIMB = sys.argv[sys.argv.index('--climb') + 1]
        if CLIMB not in ('door', 'stairs'):
            sys.exit('--climb: stairs (the default) or door')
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
        head, reach, funcs = room_parts(room, people, own)
        t = once(house, '\nfunc preprocess\n    reserve 0\n', '\n' + head + '\nfunc preprocess\n    reserve 0\n' + reach)
        t = climb.hero_main(CLIMB, room, t, once)
        t = t.rstrip('\n') + '\n' + funcs
        path = os.path.join(out, room + '.xds')
        open(path, 'w', encoding='utf-8', newline='\n').write(t)
        scripts.append(path)
    mod = os.path.join(mods, 'battle-tower')
    shutil.rmtree(mod, ignore_errors=True)

    objects = os.path.join(scratch, 'objects')
    shutil.rmtree(objects, ignore_errors=True)
    shutil.copytree(os.path.join(FILES, 'objects'), objects)
    for room in ROOMS:
        z = climb.zones(CLIMB, room)
        if z:
            p = os.path.join(objects, room + '.json')
            d = json.load(open(p, encoding='utf-8'))
            d.setdefault('zones', []).extend(z)
            json.dump(d, open(p, 'w', encoding='utf-8'), indent=1)
    run('mod', *scripts, '--out', mod, '--name', 'battle-tower', '--disc', disc, '--objects', objects,
        '--lua', os.path.join(FILES, 'scripts'))


    sr = os.path.join(mod, 'data', 'story_rooms.json')
    d = json.load(open(sr))
    for room, (base, _) in ROOMS.items():
        d['add']['floors'][room]['copy'] = base
    json.dump(d, open(sr, 'w'), indent=1)


    d['add']['floors']['tower_stage'] = {'copy': 'D4_tower_1F_1_bf'}
    json.dump(d, open(sr, 'w'), indent=1)

    for name in sorted(os.listdir(os.path.join(FILES, 'data'))):
        shutil.copy(os.path.join(FILES, 'data', name), os.path.join(mod, 'data', name))
    for room in list(ROOMS) + ['tower_stage']:
        os.makedirs(os.path.join(mod, 'rooms', room), exist_ok=True)
        shutil.copy(os.path.join(FILES, 'rooms', room + '.json'), os.path.join(mod, 'rooms', room, 'room.json'))
    climb.rooms(CLIMB, mod)
    json.dump(d, open(sr, 'w'), indent=1)

    r = subprocess.run([sys.executable, '-I', os.path.join(FILES, 'make_marker.py'), os.path.join(mod, 'rooms', 'tower_lobby', 'marker', 'tower.glb'), marker])
    if r.returncode:
        sys.exit('make_marker.py failed')
    print('wrote', mod)


RELEASED = os.path.join(HERE, '..', '..', 'mods', 'battle-tower')
sys.path.insert(0, HERE)
from plan_common import MARKER_BASE, OWN_SENTINEL, plan_ops


def write_plan(path, room, people):
    """make/<room>.plan: what the make step adds to a room's script, with no game data in it: the words, the people (in table order), the
    instructions after the script's `preprocess` start (reach), the new functions, and the pieces put into hero_main."""
    import re
    head, reach, funcs = room_parts(room, people, OWN_SENTINEL)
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
    edit = climb.hero_asm(CLIMB, room)
    if edit:
        lines.append('hero_' + edit[0])
        lines += plan_ops(edit[1])
    lines.append('end')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def write_static(mod):
    """The released mod without the rooms' scripts (no disc needed): what xdscript.py's `mod` writes besides them (objects, the Luau file,
    data/story_rooms.json, story flags), the rooms' recipes and models, the marker, make/<room>.plan (what the make script, make/make.luau (the program
    mod_make_script runs it), adds to the disc's script of a house in Agate to make the rooms' scripts on the player's PC), and the released mod.json
    and Read me."""
    import tempfile
    sys.path.insert(0, os.path.join(HERE, '..'))
    import objects_check
    shutil.rmtree(mod, ignore_errors=True)
    os.makedirs(os.path.join(mod, 'objects'))
    flags = {}
    with tempfile.TemporaryDirectory() as tmp:
        for fn in sorted(os.listdir(os.path.join(FILES, 'objects'))):
            if not fn.lower().endswith('.json'):
                continue
            room = fn[:-5]
            src = os.path.join(tmp, fn)
            d = json.load(open(os.path.join(FILES, 'objects', fn), encoding='utf-8'))
            z = climb.zones(CLIMB, room)
            if z:
                d.setdefault('zones', []).extend(z)
            json.dump(d, open(src, 'w', encoding='utf-8'), indent=1)
            doc, problems = objects_check.load(src, False, None, None)
            if problems:
                sys.exit('error: %s: %s' % (fn, '; '.join(problems)))
            for nm in objects_check.flags_of(doc):
                flags.setdefault(nm, 1)
            with open(os.path.join(mod, 'objects', fn), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(doc, f, indent=2)
                f.write('\n')
    os.makedirs(os.path.join(mod, 'scripts'))
    for fn in sorted(os.listdir(os.path.join(FILES, 'scripts'))):
        if fn.lower().endswith(('.lua', '.luau')):
            shutil.copyfile(os.path.join(FILES, 'scripts', fn), os.path.join(mod, 'scripts', fn))
    os.makedirs(os.path.join(mod, 'data'))
    if flags:
        with open(os.path.join(mod, 'data', 'story_flags.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'add': {'flags': {nm: {} for nm in sorted(flags)}}}, f, indent=2)
            f.write('\n')
    d = {'add': {'floors': {room: {'copy': base} for room, (base, _) in sorted(ROOMS.items())}}}
    d['add']['floors']['tower_stage'] = {'copy': 'D4_tower_1F_1_bf'}
    with open(os.path.join(mod, 'data', 'story_rooms.json'), 'w', encoding='utf-8', newline='\r\n') as f:
        json.dump(d, f, indent=1)
    for name in sorted(os.listdir(os.path.join(FILES, 'data'))):
        shutil.copy(os.path.join(FILES, 'data', name), os.path.join(mod, 'data', name))
    for room in list(ROOMS) + ['tower_stage']:
        os.makedirs(os.path.join(mod, 'rooms', room), exist_ok=True)
        shutil.copy(os.path.join(FILES, 'rooms', room + '.json'), os.path.join(mod, 'rooms', room, 'room.json'))
    climb.rooms(CLIMB, mod)
    r = subprocess.run([sys.executable, '-I', os.path.join(FILES, 'make_marker.py'), os.path.join(mod, 'rooms', 'tower_lobby', 'marker', 'tower.glb'), 'spire'])
    if r.returncode:
        sys.exit('make_marker.py failed')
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
