"""No-disc test of the names for a script's own variables: python -I tools/story/test_gvarnames.py  (exit 0 = pass).
A small made-up script: the names guessed from its use, `gvarname` + gvar[NAME] compile to the same bytes as the numbered text."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gvarnames
import tigafmt
import xds

ok = True


def check(cond, what):
    global ok
    print('ok  ' if cond else 'FAIL', what)
    ok &= bool(cond)


TEXT = '''xds 1
script test_room
ftbl_id 0x1

global 0 = raw(0, 1, 0x00000000)
global 1 = raw(0, 1, 0x00000000)
global 2 = raw(0, 1, 0x00000000)

func setup
    reserve 0
    push.int 5
    store gvar[0]
    cleartop 0
    return

func use
    reserve 0
    load gvar[0]
    method Floor.eventCtrlDoor
    pop 1
    push.int 1
    store gvar[1]
    cleartop 0
    return
'''
names = gvarnames.analyse(TEXT)
check(names[0][0] == 'GV0_EVENTCTRLDOOR', 'a variable handed to a call is named after the call: %s' % names[0][0])
check(names[1][0] == 'GV1_USE', 'a variable only set is named after the function that sets it: %s' % names[1][0])
check(names[2][0] == 'GV2_UNUSED', 'a variable nothing uses is UNUSED')
check(all(m.startswith('check:') for _, m in names.values()), 'every meaning starts with "check:"')
check('set in setup' in names[0][1] and 'read in use' in names[0][1], 'the meaning says where it is set and read')
named = gvarnames.apply(TEXT, names)
check('gvarname 0 GV0_EVENTCTRLDOOR' in named and 'gvar[GV0_EVENTCTRLDOOR]' in named and 'gvar[0]' not in named, 'the named text uses the names')
cmds = xds.Cmds()
try:
    plain = tigafmt.build_bin(xds.parse_text(TEXT, cmds))
    again = tigafmt.build_bin(xds.parse_text(named, cmds))
    check(plain == again, 'the named text compiles to the same bytes as the numbered one')
except Exception as e:
    check(False, 'compile: %s' % e)
check(gvarnames.strip('gvar[ABC]') == 'gvar[ABC]', 'a name that was never declared is left alone')
sys.exit(0 if ok else 1)
