"""Going up a floor between battles (battle_tower.py --climb stairs, the default; --climb door = the old way): built from the disc's own pieces.

  stairs  The battle hall's far end is Phenac mart's staircase (its rails and its steps: two pieces, M1_shop_1F model 0 joint 9 and model 1
          joint 6) with a ramp of our own under the steps (make_ramp.py) so the hero's feet follow them. After a win and "Continue" the
          opponent says the way is open and steps aside; the player walks to the stairs himself. Stepping onto the staircase (an area zone,
          "stairs", at its foot) takes him up: he climbs the steps, the picture fades as he nears the top, and he stands on a landing in the
          left wall of the next floor's waiting room, at the top of the same staircase (turned to rise towards the room, its foot in the dark),
          and walks a few steps into the room. Before a win the stairs are shut: the referee says so and the hero steps back.
          The waiting room's staircase only leads up: its steps have no ground (the hero cannot walk down them).
  door    "Continue" sends the hero straight to the waiting room by its gate (the rooms and scripts as before the climb existed).
Only the game's own commands: People walks, People.speakStart, Fade, Floor.link_16. The Luau side (scripts/battle_tower.luau) says whether
the stairs are open (tower_stairs) and whether the hero has just come up (tower_arrived).
(An elevator trial, Realgam Tower's glass lift, was tried on branch tower-climb090 at 18df8bad and left out: the stairs were chosen.)"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NL = '\n'


def asm(*lines):
    return ''.join('    ' + l + NL if not l.endswith(':') else '  ' + l + NL for l in lines)


def walk_to(x, y, z, wait=True, who='load preset[128]'):
    out = ['push.float %s' % float(z), 'push.float %s' % float(y), 'push.float %s' % float(x), 'push.int 1', who,
           'method People.walkToXYZ_24', 'pop 5']
    if wait:
        out += ['push.int 1', who, 'method People.moveCheck', 'pop 2']
    return out


def wait(seconds):
    return ['push.float %s' % float(seconds), 'loadref preset[39]', 'method Task.scriptWaitTime', 'pop 2']


def link(room, entrance):
    return ['push.int %d' % entrance, 'floor @%s' % room, 'loadref preset[38]', 'method Floor.link_16', 'pop 3']


def speak(line, who):
    return ['push.int @%s' % line, 'push.int 1', who, 'method People.speakStart_49', 'pop 3']




EVENT_ON = ['loadref preset[43]', 'method Hero.moveInitEvent', 'pop 1']
EVENT_OFF = ['loadref preset[43]', 'method Hero.moveTermEvent', 'pop 1']


def func(name, body, locals_=0):
    return NL + 'func %s' % name + NL + asm('reserve %d' % locals_, *body, 'cleartop %d' % locals_, 'return')




STAIRS_ZONE = {'x': 0, 'y': 0, 'z': -81, 'radius': 14}
STAIRS_FOOT = (0, -72)
STAIRS_BACK = (0, -52)
FOE_ASIDE = (-18, -34)
FOE_WON_LINE = ("{07 00}Well battled! The way up is open.{00}Take the stairs behind me to the{00}next floor.{02}")
STAIRS_SHUT_LINE = "{07 00}The stairs lead up to the next floor.{00}Win your battle first!{02}"

LANDING_Z = 11


WELL_HALF = 9
WELL_BOTTOM = -40
WELL_HEIGHT = 62
WELL_END_X = -120
WELL_TOP_X = -54
PARAPET = 7
LANDING = (-51, LANDING_Z)
LANDING_OUT = (-37, LANDING_Z)
LANDING_TURN = (-34.2, LANDING_Z - 4.2)


def texts(climb, room):
    """Extra text lines of a room's script."""
    if climb == 'stairs' and room == 'tower_floor':
        return 'text @foe_won_line "%s"\ntext @stairs_shut_line "%s"\n' % (FOE_WON_LINE, STAIRS_SHUT_LINE)
    return ''


def zones(climb, room):
    """Area zones a room's objects file gets (objects/<room>.json "zones")."""
    if climb == 'stairs' and room == 'tower_floor':
        return [{'name': 'stairs', 'area': dict(STAIRS_ZONE)}]
    return []


def foe_talk(climb, person, fight):
    """A hall opponent's talk body (`fight` = his line and the battle, from battle_tower.py) with the stairs' parts: once the stairs are
    open (a win, then Continue) he only says the way is open; right after the win he says it and steps aside."""
    if climb != 'stairs':
        return fight
    open_ = asm('lua "tower_stairs" 0', 'load reg[0]', 'push.int 1', 'expr eq', 'jz fight_' + person,
                *speak('foe_won_line', 'loadref arg[1]'), 'jmp talk_done_' + person, 'fight_' + person + ':')
    return open_ + fight + asm('talk_done_' + person + ':')


def after_win(climb, person):
    """Room-script lines after a won battle's "Continue" (reg[0] == 1)."""
    if climb != 'stairs':
        return None


    return asm(*speak('foe_won_line', 'loadref arg[1]'), *walk_to(FOE_ASIDE[0], 0, FOE_ASIDE[1], wait=False, who='loadref arg[1]'))


def script(climb, room, reach, funcs, referee):
    if climb == 'stairs':
        if room == 'tower_floor':


            funcs += func('tower_climb', ['lua "tower_climbing" 0'] + EVENT_ON + walk_to(STAIRS_FOOT[0], 0, STAIRS_FOOT[1]) +
                          walk_to(0, 20, -112, wait=False) + wait(1.6) + link('tower_wait', 3))
            funcs += func('tower_stairs_shut', EVENT_ON + speak('stairs_shut_line', 'load preset[%d]' % referee) +
                          walk_to(STAIRS_BACK[0], 0, STAIRS_BACK[1]) + EVENT_OFF)
        if room == 'tower_wait':
            funcs += func('tower_arrive', EVENT_ON + walk_to(LANDING_OUT[0], 0, LANDING_OUT[1]) + walk_to(LANDING_TURN[0], 0, LANDING_TURN[1]) + EVENT_OFF)
    return reach, funcs


HALL_LOOP = '    pop 1\n    jmp L2\n'


def hero_asm(climb, room):
    """The code the hall's / the waiting room's hero_main gets: ('loop', code) = put in the hall's hero_main loop right before its closing
    `pop 1`, `jmp` (it watches the stairs' zone); ('head', code) = put at the start of the waiting room's hero_main, after its `reserve 1`
    (it asks the Luau side whether the hero has just come up, tower_arrived, and then walks him off the landing). None = no change."""
    if climb != 'stairs':
        return None
    if room == 'tower_floor':
        return 'loop', asm('zone @stairs', 'load reg[0]', 'push.int 1', 'expr eq', 'jz stairs_out', 'lua "tower_stairs" 0', 'load reg[0]',
                           'push.int 1', 'expr eq', 'jz stairs_shut', 'call tower_climb', 'jmp stairs_out', 'stairs_shut:', 'call tower_stairs_shut',
                           'stairs_out:')
    if room == 'tower_wait':
        return 'head', asm('lua "tower_arrived" 0', 'load reg[0]', 'push.int 1', 'expr eq', 'jz arrive_skip', 'call tower_arrive', 'arrive_skip:')
    return None


def hero_main(climb, room, text, once):
    """Applies hero_asm to the decompiled text of the room's script."""
    edit = hero_asm(climb, room)
    if edit is None:
        return text
    if edit[0] == 'loop':
        start = text.index('func hero_main')
        end = text.index('\nfunc ', start + 1)
        body = text[start:end]
        return text[:start] + once(body, HALL_LOOP, '    pop 1\n' + edit[1] + '    jmp L2\n') + text[end:]
    head = 'func hero_main' + NL + '    reserve 1' + NL
    return once(text, head, head + edit[1])



def _load(mod, room):
    p = os.path.join(mod, 'rooms', room, 'room.json')
    return p, json.load(open(p, encoding='utf-8'))


def _save(p, r):
    with open(p, 'w', encoding='utf-8', newline='\r\n') as f:
        json.dump(r, f, indent=1)


def _ramp(mod, room, name, *args):
    os.makedirs(os.path.join(mod, 'rooms', room, 'parts'), exist_ok=True)
    out = os.path.join(mod, 'rooms', room, 'parts', name)
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'make_ramp.py'), out] + [str(a) for a in args])
    if r.returncode:
        sys.exit('make_ramp.py failed')
    return 'parts/' + name


def _far_end(r, depth, half):
    """The hall's far alcove: half-width `half`, back wall at z = -depth (was 22 wide each way, 84 deep)."""
    out = []
    for x, z in r['shape']['outline']:
        if z == -84:
            out.append([half if x > 0 else -half, -depth])
        elif z == -70 and abs(x) == 22:
            out.append([half if x > 0 else -half, -70])
        else:
            out.append([x, z])
    r['shape']['outline'] = out
    for d in r['shape']['doors']:
        if d['at'] == [0, -84]:
            d['at'] = [0, -depth]
    r['pieces'] = [p for p in r['pieces'] if not (p.get('from') == 'D2_pc_1F' and p.get('joint') == 10 and p['at'][2] < -60)]


def rooms(climb, mod):
    if climb == 'door':
        return
    hp, hall = _load(mod, 'tower_floor')
    wp, wroom = _load(mod, 'tower_wait')

    _far_end(hall, 106, 10.5)
    for d in hall['shape']['doors']:
        if d['at'] == [0, -106]:
            d.update({'width': 15, 'step': 0, 'entrance': 3})
            d.pop('step_surface', None)
    hall['pieces'] += [
        {'from': 'M1_shop_1F', 'model': 0, 'joint': 9, 'at': [0, 0, -86], 'collide': 'none'},
        {'from': 'M1_shop_1F', 'model': 1, 'joint': 6, 'at': [0, 0, -87.6], 'collide': 'none'},
        {'gltf': _ramp(mod, 'tower_floor', 'stairs_up.glb', 17, 37, 20, '--landing', 14), 'at': [0, 0, -69.1], 'collide': 'mesh'},
    ]








    sz = LANDING_Z
    wroom['pieces'] += [
        {'from': 'M1_shop_1F', 'model': 0, 'joint': 9, 'at': [-74.1, -20, sz], 'turn': -90, 'collide': 'none'},
        {'from': 'M1_shop_1F', 'model': 1, 'joint': 6, 'at': [-72.5, -20, sz], 'turn': -90, 'collide': 'none'},
        {'gltf': _ramp(mod, 'tower_wait', 'stairs_down.glb', 17, 37, 20, '--no-end'),
         'at': [-91, -20, sz], 'turn': -90, 'collide': 'none'},
    ]
    sh = wroom['shape']
    sh['walls']['ends'] = 'bands'
    n0, s0 = sz - WELL_HALF, sz + WELL_HALF
    sh['doors'].append({'at': [-44, sz], 'width': 2 * WELL_HALF, 'step': 0})
    sh.setdefault('ground', []).append({'area': [WELL_TOP_X, n0, -44, s0], 'surface': 'sand'})
    sh['ground'].append({'area': [WELL_END_X, n0, WELL_TOP_X, s0], 'surface': 'sand', 'y': -20.05})
    tall = [{'surface': 'panel', 'to': 12 - WELL_BOTTOM}, {'surface': 'relief', 'to': WELL_HEIGHT - WELL_BOTTOM}]
    sh['extra_walls'] = [

        {'line': [-47, n0, WELL_END_X, n0], 'y': WELL_BOTTOM, 'height': WELL_HEIGHT - WELL_BOTTOM, 'bands': tall, 'thickness': 3},

        {'line': [WELL_END_X, n0, WELL_END_X, s0], 'y': WELL_BOTTOM, 'height': WELL_HEIGHT - WELL_BOTTOM, 'bands': tall, 'thickness': 3},
    ]


    pieces = [(-47, WELL_TOP_X, 9)]
    xs = [WELL_TOP_X, -63, -72, -81, -91, WELL_END_X]
    for a, b in zip(xs, xs[1:]):
        mid = max(-91, (a + b) / 2)
        pieces.append((a, b, round(-20 * (WELL_TOP_X - mid) / 37 + PARAPET, 1)))
    for a, b, top in pieces:
        sh['extra_walls'].append({'line': [b, s0, a, s0], 'y': WELL_BOTTOM, 'height': top - WELL_BOTTOM, 'thickness': 3,
                                  'bands': [{'surface': 'panel', 'to': top - WELL_BOTTOM}], 'collide': a == -47})
    wroom.setdefault('walls', {}).setdefault('add', []).append({'line': [-53, sz - 8, -53, sz + 8], 'y': 0, 'height': 30})
    wroom['entrances'].append({'x': LANDING[0], 'y': 0, 'z': sz, 'angle': 90})
    _save(hp, hall)
    _save(wp, wroom)
