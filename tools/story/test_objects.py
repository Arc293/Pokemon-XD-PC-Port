"""No-disc test of the story tool's people / zone words and the objects file check: python -I tools/story/test_objects.py  (exit 0 = pass).
The stand-in of a person must be the same as Tiga_PersonPlaceholder in engine/formats/tiga_check.c (mods_test checks the same rule)."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import objects_check
import tigafmt
import xds

ok = True


def check(cond, what):
    global ok
    print('ok  ' if cond else 'FAIL', what)
    ok &= bool(cond)


check(tigafmt.person_placeholder('guard') == 0x7B000000 | (tigafmt.flag_placeholder('guard') & 0xFFFFFF), 'a person stand-in is the flag hash with 0x7B in front')
text = '''xds 1
script test_room
ftbl_id 0x1
people 0 = (0x0, 0x64)
person @guide
person @clerk
func guide_talk
    push.people @clerk
    push.people @guide
    zone @hall
    zone @hall
    return
'''
cmds = xds.Cmds()
s = xds.parse_text(text, cmds)
check(s.persons == {'guide': 1, 'clerk': 2}, 'person @name adds a people-table entry after the existing ones')
check(s.people[1] == (tigafmt.THIS_ROOM, tigafmt.person_placeholder('guide')), 'its entry is (this room, the stand-in)')
ops = [(it[1], it[2]) for it in s.items if it[0] == 'op']
check(ops[0] == ('push.people', [2]) and ops[1] == ('push.people', [1]), 'push.people @name is the entry number')
check(s.zones == ['hall'] and ops[5] == ('push.str', [b'zone:hall']), 'zone @name asks the Lua bridge for "zone:name" (named once)')
back = tigafmt.parse_bin(tigafmt.build_bin(s))
check(back.people == s.people, 'the people table survives compiling and reading back')
for bad, why in (('person guide', 'written person @name'), ('person @guide\nperson @guide', 'declared twice'), ('push.people @nobody', 'unknown person')):
    try:
        xds.parse_text(text.replace('person @clerk', bad) if bad.startswith('person') else text.replace('push.people @clerk', bad), cmds)
        check(False, bad + ' is refused')
    except tigafmt.FormatError as e:
        check(why in str(e), bad.split('\n')[0] + ' is refused with the reason')

good = {'people': [{'name': 'guide', 'model': 10, 'talk': 'guide_talk'}], 'zones': [{'name': 'hall', 'area': {'x': 0, 'y': 0, 'z': 0, 'radius': 5}}],
        'chests': [{'name': 'c', 'item': 'X', 'flag': 'cf'}], 'doors': [{'name': 'd', 'like': 3, 'open_flag': 'df'}], 'music': {'bgm': 5, 'flag': 'mf'}}
with tempfile.TemporaryDirectory() as d:
    def run(doc, persons={'guide': 1}, funcs=('guide_talk',), zones=('hall',)):
        p = os.path.join(d, 'r.json')
        json.dump(doc, open(p, 'w'))
        return objects_check.load(p, persons, list(funcs), list(zones))[1]
    check(run(good) == [], 'a good file passes')
    check(sorted(objects_check.flags_of(good)) == ['cf', 'df', 'mf'], 'chest, door and music flags are collected for the mod to declare')
    bad = json.loads(json.dumps(good))
    bad['people'][0]['talk'] = 'nope'
    check(any('no function "nope"' in x for x in run(bad)), 'a talk function that is not in the script is told')
    check(any('no `person @guide`' in x for x in run(good, persons={})), 'a person the script does not declare is told')
    check(any('no script of this mod' in x for x in run(good, persons=None)), 'people without a script of the room are told')
    bad = {'chests': [{'name': 'c', 'item': 'X'}], 'zones': [{'name': 'z', 'on': 'stomp', 'event': 1}], 'oops': 1}
    msgs = ' | '.join(run(bad))
    check('needs a "flag"' in msgs and 'walk, touch or check' in msgs and '"oops"' in msgs, 'a chest without a flag, a bad zone kind and a stray key are told')
sys.exit(0 if ok else 1)
