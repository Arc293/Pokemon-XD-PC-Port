"""No-disc test of the story tool's flag words: python -I tools/story/test_flags.py  (exit 0 = pass).
The stand-in numbers must be the same as Tiga_FlagPlaceholder in engine/formats/tiga_check.c (mods_test checks the same values)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tigafmt
import xds

ok = True


def check(cond, what):
    global ok
    print('ok  ' if cond else 'FAIL', what)
    ok &= bool(cond)


check(tigafmt.flag_placeholder('my_quest_started') == 0x7e7a6aa9 and tigafmt.flag_placeholder('a') == 0x7e0c29c8,
      'the stand-in number of a name is the one the game computes')
text = '''xds 1
script test_room
ftbl_id 0x1
func main
    flag @quest
    method G.flagOn
    pop 1
    flag @quest
    flagbits @counter 4
    return
'''
s = xds.parse_text(text, xds.Cmds())
check(s.flags == {'quest': 1, 'counter': 4}, 'flag and flagbits are collected (default 1 bit)')
ints = [it[2][0] for it in s.items if it[0] == 'op' and it[1] == 'push.int']
check(ints == [tigafmt.flag_placeholder('quest')] * 2, 'each `flag @name` is a push.int of the stand-in number')
blob = tigafmt.build_bin(s)
check([it[2][0] for it in tigafmt.parse_bin(blob).items if it[0] == 'op' and it[1] == 'push.int'] == ints, 'it survives compile and read back')
try:
    xds.parse_text(text.replace('@quest', 'quest', 1), xds.Cmds())
    check(False, 'a flag without @ is refused')
except tigafmt.FormatError as e:
    check('story flag is written' in str(e), 'a flag without @ is refused with the reason')

g = xds.parse_text(text.replace('flag @quest', 'flag game.STORY_PROGRESS', 1), xds.Cmds())
gints = [it[2][0] for it in g.items if it[0] == 'op' and it[1] == 'push.int']
check(gints[0] == 964, '`flag game.STORY_PROGRESS` is a push.int of the game flag number (964)')
try:
    xds.parse_text(text.replace('flag @quest', 'flag game.NO_SUCH_FLAG', 1), xds.Cmds())
    check(False, 'an unknown game flag name is refused')
except tigafmt.FormatError as e:
    check('no story flag named' in str(e), 'an unknown game flag name is refused with the list of known ones')
sys.exit(0 if ok else 1)
