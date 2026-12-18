"""No-disc test of the story tool's room and Lua words: python -I tools/story/test_rooms.py  (exit 0 = pass).
The room stand-in number must be the same as Tiga_FloorPlaceholder in engine/formats/tiga_check.c (mods_test checks the same values)."""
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


check(tigafmt.floor_placeholder('my_quest_started') == 0x7d7a6aa9, 'the stand-in number of a room is the flag hash with 0x7D in front')
text = '''xds 1
script test_room
newroom my_room
ftbl_id 0x1
func main
    floor @my_room
    lua "quest_check" 0
    lua "two" 5 0x10
    floor @my_room
    return
'''
cmds = xds.Cmds()
s = xds.parse_text(text, cmds)
check(s.newroom == 'my_room' and s.floors == ['my_room'], 'newroom and floor @name are collected (a name once)')
check(s.lua_calls == ['quest_check', 'two'], 'the Lua calls are collected')
ops = [(it[1], it[2]) for it in s.items if it[0] == 'op']
check(ops[0] == ('push.int', [tigafmt.floor_placeholder('my_room')]), 'floor @name is a push.int of the stand-in number')
check(ops[1:7] == [('push.int', [0]), ('push.int', [0]), ('push.int', [0]), ('push.str', [b'quest_check']), ('method', [0, 0x100]), ('pop', [4])],
      'lua "name" is: three numbers (0), the name, the game\'s command 0x100, pop 4')
check(ops[7:10] == [('push.int', [0]), ('push.int', [16]), ('push.int', [5])], 'the numbers are pushed last first (the first is the function\'s a)')
blob = tigafmt.build_bin(s)
check(tigafmt.parse_bin(blob).items is not None, 'it compiles and reads back')
for bad, why in (('lua "x" 1 2 3 4', 'at most three'), ('floor my_room', 'written floor @name')):
    try:
        xds.parse_text(text.replace('lua "quest_check" 0', bad).replace('    floor @my_room\n    lua', '    lua', 1) if 'lua' in bad else
                       text.replace('floor @my_room', bad, 1), cmds)
        check(False, bad + ' is refused')
    except tigafmt.FormatError as e:
        check(why in str(e), bad + ' is refused with the reason')
sys.exit(0 if ok else 1)
