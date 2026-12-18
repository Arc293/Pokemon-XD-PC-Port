"""Checks a mod's objects/<room>.json (people, zones, chests, music, doors of a room) the way the game reads it, before the mod is shipped.
Same rules as games/xd/src/data/xd_objects.cpp (which is what the game uses; this is the early warning). Docs: docs/modding/story-objects.md"""
import json
import re

NAME = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,39}$')
KEYS = {
    'file': {'people', 'replace_people', 'zones', 'chests', 'doors', 'music'},
    'person': {'name', 'model', 'x', 'y', 'z', 'angle', 'talk', 'move', 'behavior', 'solid', 'visible', 'look_at_hero',
               'talk_through_walls', 'talk_start', 'talk_end', 'name_text', 'blend', 'motion'},
    'zone': {'name', 'on', 'event', 'run', 'args', 'area'},
    'chest': {'name', 'x', 'y', 'z', 'angle', 'item', 'count', 'flag', 'look', 'kind'},
    'door': {'name', 'like', 'type', 'part', 'collision', 'open_anim', 'close_anim', 'resource', 'open_flag', 'close_flag'},
}
LIMITS = {'people': 48, 'zones': 64, 'chests': 48, 'doors': 16}


def load(path, persons, funcs, zones_asked):
    """(document, problems). persons: {name: index} the room's script declares with `person @name` (None: no script of the mod for the room);
    funcs: the script's function names; zones_asked: the `zone @name` names the script uses."""
    try:
        doc = json.load(open(path, encoding='utf-8'))
    except (ValueError, OSError) as e:
        return None, ['not valid JSON: %s' % e]
    p = []
    if not isinstance(doc, dict):
        return doc, ['the file must be an object { ... }']
    for k in doc:
        if k not in KEYS['file']:
            p.append('"%s" is not a field of the file (people, replace_people, zones, chests, doors, music)' % k)
    for key, kind in (('people', 'person'), ('zones', 'zone'), ('chests', 'chest'), ('doors', 'door')):
        items = doc.get(key, [])
        if not isinstance(items, list):
            p.append('"%s" must be a list' % key)
            continue
        if len(items) > LIMITS[key]:
            p.append('"%s": at most %d' % (key, LIMITS[key]))
        seen = set()
        for it in items:
            if not isinstance(it, dict):
                p.append('every entry of "%s" must be an object' % key)
                continue
            nm = it.get('name')
            if not isinstance(nm, str) or not NAME.match(nm):
                p.append('a %s needs a "name" (letters, digits, _; up to 40)' % kind)
                continue
            if nm in seen:
                p.append('%s name "%s" is used twice' % (kind, nm))
            seen.add(nm)
            for k in it:
                if k not in KEYS[kind]:
                    p.append('%s "%s": "%s" is not a field' % (kind, nm, k))
            if kind == 'person':
                if persons is False:
                    pass
                elif persons is None:
                    p.append('person "%s": the room has no script of this mod (give the room\'s .xds with `person @%s`)' % (nm, nm))
                elif nm not in persons:
                    p.append('person "%s": the room\'s script has no `person @%s` line (it lists the person so talk scripts run)' % (nm, nm))
                if not isinstance(it.get('model'), int):
                    p.append('person "%s" needs a whole-number "model" (a row of peopleInfoData)' % nm)
                for fk in ('talk', 'move'):
                    if persons is not False and fk in it and (funcs is None or it[fk] not in funcs):
                        p.append('person "%s": the room\'s script has no function "%s"' % (nm, it[fk]))
            if kind == 'zone':
                if 'area' in it:
                    if zones_asked is not None and nm not in zones_asked:
                        print('warning: zone "%s" is an area zone, but the room\'s script never asks `zone @%s`' % (nm, nm))
                else:
                    if not isinstance(it.get('event'), int):
                        p.append('zone "%s" needs an "event" (the map\'s event number) or an "area"' % nm)
                    if it.get('on', 'walk') not in ('walk', 'touch', 'check'):
                        p.append('zone "%s": "on" must be walk, touch or check' % nm)
                    if persons is not False and 'run' in it and (funcs is None or it['run'] not in funcs):
                        p.append('zone "%s": the room\'s script has no function "%s"' % (nm, it['run']))
            if kind == 'chest':
                if 'item' not in it and it.get('kind') != 'money':
                    p.append('chest "%s" needs an "item"' % nm)
                if not isinstance(it.get('flag'), str):
                    p.append('chest "%s" needs a "flag" (a story flag of the mod: how the game remembers it was taken)' % nm)
            if kind == 'door' and not isinstance(it.get('like'), int):
                p.append('door "%s" needs "like": a row of the disc\'s floor_door_list' % nm)
    m = doc.get('music')
    if isinstance(m, dict) and 'like' not in m and 'bgm' not in m:
        p.append('"music" needs "like" (a room of the disc) or "bgm" (a sound number)')
    mine = len(doc.get('people', [])) + len(doc.get('chests', [])) if isinstance(doc.get('people', []), list) and isinstance(doc.get('chests', []), list) else 0
    if mine > 40:
        p.append('warning: %d people + chests of the mod; the game has ONE pool of 48 people (hero, party, the room own people, every chest), the room own + yours + chests must stay at 44 or fewer' % mine)
    return doc, p


def flags_of(doc):
    """The story flags the objects use: the tool declares them (1 bit each) in data/story_flags.json."""
    out = []
    for c in doc.get('chests', []):
        out.append(c['flag'])
    for d in doc.get('doors', []):
        out.extend(d[k] for k in ('open_flag', 'close_flag') if k in d)
    m = doc.get('music')
    if isinstance(m, dict) and 'flag' in m:
        out.append(m['flag'])
    return out


def summary(doc):
    return ', '.join('%d %s' % (len(doc.get(k, [])), k) for k in ('people', 'zones', 'chests', 'doors') if doc.get(k)) + \
        (', music' if doc.get('music') is not None else '')
