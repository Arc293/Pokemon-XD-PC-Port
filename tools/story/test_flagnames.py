"""The auto-made story flag names: the story tool's (flagnames.py) and the game's (xd_data_mods --names flag_auto) must agree.

  python -I tools/story/test_flagnames.py <disc> <xd_data_mods.exe>

Needs the player's disc (read only) and the built xd_data_mods tool. The code-named flags (games/xd/data/story_flag_names.txt) are left out of the game's
list when the names are built for scripts, so the comparison leaves them out of both sides too. Exit 0 = all agree."""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flagnames
import xds

ok = True


def check(cond, what):
    global ok
    print(('ok   ' if cond else 'FAIL ') + what)
    ok = ok and cond


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    disc, tool = argv[0], os.path.abspath(argv[1])
    code = set(xds.game_flag_names()[1])

    env = dict(os.environ)
    env.setdefault('XD_SETTINGS_DIR', os.path.join(os.environ.get('TEMP', '.'), 'xd_flagnames_test'))
    os.makedirs(env['XD_SETTINGS_DIR'], exist_ok=True)
    named = set(code)
    for lst in ('flag',):
        out = subprocess.run([tool, disc, '--names', lst], capture_output=True, text=True, env=env).stdout
        for line in out.splitlines():
            m = re.match(r'\s*(\d+)\s+\S+', line)
            if m:
                named.add(int(m.group(1)))
    py = {n: (name, meaning) for n, name, meaning in flagnames.autoname(flagnames.scan_disc(disc), named, flagnames.story_steps(tool, disc, env))}
    out = subprocess.run([tool, disc, '--names', 'flag_auto'], capture_output=True, text=True, env=env).stdout
    cpp = {}
    for line in out.splitlines():
        m = re.match(r'\s*(\d+)\s+(\S+)\s+\(check: (.*)\)$', line)
        if m and int(m.group(1)) not in code:
            cpp[int(m.group(1))] = (m.group(2), m.group(3))
    check(len(py) > 500, 'the python tool names more than 500 flags (%d)' % len(py))
    check(set(py) == set(cpp), 'the same flags are named (python %d, game %d)' % (len(py), len(cpp)))
    names_same = [k for k in py if k in cpp and py[k][0] == cpp[k][0]]
    check(len(names_same) == len(py) == len(cpp), 'every name is the same (%d of %d)' % (len(names_same), len(py)))
    meaning_same = [k for k in py if k in cpp and py[k][1] == cpp[k][1]]
    check(len(meaning_same) == len(py), 'every meaning is the same (%d of %d)' % (len(meaning_same), len(py)))
    for k in [k for k in py if k in cpp and py[k] != cpp[k]][:3]:
        print('  differs', k, py[k], cpp[k])
    check(all(re.fullmatch(r'[A-Z][A-Z0-9_]*', v[0]) for v in py.values()), 'every name is capitals, digits and _ only')
    check(len({v[0] for v in py.values()}) == len(py), 'no two flags share a name')
    check(all(v[0].endswith('_%d' % k) for k, v in py.items()), 'every name ends with its flag number')
    check(all(v[1] for v in py.values()), 'every flag has a meaning')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
