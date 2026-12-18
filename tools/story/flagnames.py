"""Names for the game's story flags that no table names, made from the room scripts on the PLAYER'S disc.

  flagnames.py <disc> [--named <file>] [--out <file>] [--check]

The same job the game does at start (games/xd/src/data/xd_flag_scan.cpp), here for the story tool and for checking the game's answer.
Nothing of the game is stored: the names are made every time from your disc (the game keeps a copy in its own cache folder).

  - every script of every room is read; the calls that switch a flag on / off / to a value (G.flagOn/Off/Set) or test it are collected
    (a script function that sets the story value 964 also tells which story step a flag belongs to);
  - a flag a script uses with a plain number and that has no name yet gets one: [BEAT_|GOT_|CHECK_|STATE_] + the room + the function
    that sets it + the number (BEAT_ when that function starts a battle, GOT_ when it gives a Pokemon, STATE_ when several values are set,
    CHECK_ when it is only ever tested);
  - the meaning column says where it is set and tested. THE NAMES ARE GUESSES: read the meaning before relying on one.

--named <file> lists the flags that already have a name (lines starting with the flag number, tab-separated); those are left out.
Output lines: number<TAB>NAME<TAB>meaning, in the order: tied to a story step, then battle / gift, then the rest."""
import os
import re
import struct
import sys
import collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc as discmod

GENERIC = {'hero_main', 'preprocess', 'anywaysave_restart', 'postprocess', 'modify_floor', 'sound_start', 'play_init',
           'play_scene', 'pushpop_preprocess', 'battleevent', 'black_out', '?'}
STORY_FLAG = 964


def _be(d, o):
    return struct.unpack_from('>I', d, o)[0]


def _chunks(d):
    out = {}
    size = _be(d, 4)
    p = 0x10
    while p < size:
        tag = d[p:p + 4].decode('latin1')
        csz = _be(d, p + 4)
        no = _be(d, p + 8)
        out.setdefault((tag, no), (p, csz))
        if csz <= 0:
            break
        p += csz
    return out


def _parse(d):
    ch = _chunks(d)
    code, ftbl = ch.get(('CODE', 0)), ch.get(('FTBL', 0))
    if not code:
        return None
    cp, cs = code
    codes = d[cp + 0x20:cp + cs]
    funcs = []
    if ftbl:
        fp, _ = ftbl
        for i in range(_be(d, fp + 0x10)):
            ci, no = struct.unpack('>II', d[fp + 0x20 + 8 * i:fp + 0x28 + 8 * i])
            funcs.append((ci, d[fp + no:d.index(b'\0', fp + no)].decode('latin1')))
    return codes, sorted(funcs)


def _method_calls(codes):
    """Yield (index, class, method, args): every method call with the literal arguments the stack holds (top first)."""
    n = len(codes) // 4
    i = 0
    stack = []
    while i < n:
        op, a, b = struct.unpack('>BBh', codes[4 * i:4 * i + 4])
        ub = b & 0xFFFF
        if op == 2:
            if a <= 2 or a == 0x35:
                imm = None
                if i + 1 < n:
                    imm = struct.unpack('>f' if a == 2 else '>i', codes[4 * (i + 1):4 * (i + 1) + 4])[0]
                stack.append(imm)
                i += 2
                continue
            stack.append('s' if a == 3 else ('lit', a, ub))
            i += 1
            continue
        if op in (3, 0x11):
            stack.append(('var', a & 0xF, b))
        elif op in (4, 5):
            if stack:
                stack.pop()
        elif op == 1:
            if a < 0x20:
                if stack:
                    stack[-1] = ('expr',)
            else:
                if stack:
                    stack.pop()
                if stack:
                    stack[-1] = ('expr',)
        elif op == 6:
            for _ in range(a):
                if stack:
                    stack.pop()
        elif op == 13:
            stack.extend([None] * a)
        elif op == 14:
            for _ in range(a):
                if stack:
                    stack.pop()
        elif op in (10, 11):
            if stack:
                stack.pop()
        elif op == 9:
            yield i, a, ub, list(reversed(stack[-8:]))
        i += 1


def scan_disc(path):
    """-> {script name: [(function, class, method, [args...])]} for every room script of the disc."""
    d = discmod.Disc(path)
    res = {}
    for p in sorted(d.files):
        if not p.endswith('.fsys'):
            continue
        data = d.file(p)
        if data[:4] != b'FSYS':
            continue
        stem = os.path.basename(p)[:-5]
        for k, nm, t, get in discmod.fsys_entries(data):
            if t != 7:
                continue
            blob = get()
            if blob[:4] != b'TCOD':
                continue
            parsed = _parse(blob)
            if not parsed:
                continue
            codes, funcs = parsed

            def fname(idx):
                best = None
                for c, name in funcs:
                    if c <= idx:
                        best = name
                return best or '?'
            ev = [(fname(i), cls, m, [x if isinstance(x, (int, float)) or x is None else str(x) for x in args[:6]])
                  for i, cls, m, args in _method_calls(codes)]
            res['%s#%d' % (stem, k)] = ev
    return res


def story_steps(tool, disc, env=None):
    """{story value: "040 Beat Chobin"} from the game's own list (xd_data_mods <disc> --names story_step); {} without the tool."""
    import subprocess
    steps = {}
    if not tool or not os.path.exists(tool):
        return steps
    out = subprocess.run([tool, disc, '--names', 'story_step'], capture_output=True, text=True, env=env).stdout
    for line in out.splitlines():
        m = re.match(r'\s*(\d+)\s+(.*)$', line)
        if m:
            steps.setdefault(int(m.group(1)), '%03d %s' % (int(m.group(1)), m.group(2)))
    return steps


def autoname(events, named, steps):
    """events: scan_disc's result. named: flag numbers that already have a name. steps: {story value: text}. -> [(number, name, meaning)]"""
    use = collections.defaultdict(lambda: {'set': [], 'test': []})
    info = {}
    for scr, evs in events.items():
        byf = collections.defaultdict(list)
        for e in evs:
            byf[e[0]].append(e)
        for fn, es in byf.items():
            story = [e[3][1] for e in es if e[1] == 0 and e[2] == 0x83 and e[3][:1] == [STORY_FLAG] and isinstance(e[3][1], int)]
            fights = [e[3][1] for e in es if e[1] == 42 and e[2] in (0x10, 0x11) and len(e[3]) > 1 and isinstance(e[3][1], int)]
            gifts = [e[3][1] if isinstance(e[3][1], int) else 'a computed value' for e in es if e[1] == 43 and e[2] == 0x25 and len(e[3]) > 1]
            info[(scr, fn)] = (story, fights, gifts)
            for e in es:
                if e[1] != 0 or not e[3] or not isinstance(e[3][0], int):
                    continue
                fid = e[3][0]
                if e[2] in (0x81, 0x82, 0x83):
                    val = {0x81: 'on', 0x82: 'off'}.get(e[2], 'set=%s' % (e[3][1] if len(e[3]) > 1 and isinstance(e[3][1], int) else ('a computed value' if len(e[3]) > 1 else '?')))
                    use[fid]['set'].append((scr, fn, val))
                elif e[2] in (0x84, 0x85):
                    use[fid]['test'].append((scr, fn))
    room = lambda s: s.split('#')[0]
    ident = lambda t: re.sub(r'[^A-Za-z0-9]+', '_', t).strip('_').upper()
    rows = []
    for fid, v in use.items():
        if fid in named or fid == 0:
            continue
        sets, tests = v['set'], v['test']
        on = [s for s in sets if s[2] == 'on'] or sets
        pick = None
        for s in on:
            if s[1] not in GENERIC:
                pick = s
                break
        pick = pick or (on[0] if on else None)
        kind, extra = '', []
        if pick:
            story, fights, gifts = info.get((pick[0], pick[1]), ([], [], []))
            multi = any(x[2].startswith('set=') and x[2] not in ('set=0', 'set=1') for x in sets)
            switched_on = pick[2] in ('on', 'set=1')
            if fights:
                extra.append('same function starts battle %s' % ','.join(map(str, fights[:3])))
                if switched_on and not multi:
                    kind = 'BEAT_'
            if gifts:
                extra.append('same function gives gift kind %s' % ','.join(map(str, gifts[:3])))
                if switched_on and not multi:
                    kind = kind or 'GOT_'
            if multi:
                kind = 'STATE_'
                extra.insert(0, 'a multi-value STATE (several values set), not a yes/no flag')
            if story:
                extra.append('same function sets story step %s (%s)' % (story[-1], steps.get(story[-1], '?')))
            base = room(pick[0]) + ('' if pick[1] in GENERIC else '_' + pick[1])
        else:
            t = next((t for t in tests if t[1] not in GENERIC), tests[0] if tests else ('?', '?'))
            base = room(t[0]) + ('' if t[1] in GENERIC else '_' + t[1])
            kind = 'CHECK_'
        name = kind + ident(base) + '_%d' % fid
        rooms = sorted({room(s[0]) for s in sets + tests})
        meaning = []
        if sets:
            meaning.append('set: ' + '; '.join('%s %s %s' % (room(s[0]), s[1], s[2]) for s in sets[:4]) + (' ...' if len(sets) > 4 else ''))
        else:
            meaning.append('never set by a script with a literal id (set by code or computed id)')
        meaning.append('tested in %d place(s) (%s)' % (len(tests), ', '.join(rooms[:5]) + (' ...' if len(rooms) > 5 else '')))
        meaning += extra
        prio = 0 if any('story step' in e for e in extra) else (1 if kind in ('BEAT_', 'GOT_') else 2)
        rows.append((prio, fid, name, ' | '.join(meaning)))
    rows.sort()
    return [(fid, n, m) for _, fid, n, m in rows]


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    named, out, steps = set(), None, {}
    i = 1
    while i < len(argv):
        if argv[i] == '--named' and i + 1 < len(argv):
            for line in open(argv[i + 1], encoding='utf-8'):
                p = line.split('\t')
                if line[:1].isdigit():
                    named.add(int(p[0]))
                elif line.startswith('#STEP'):
                    q = line.rstrip('\n').split('\t')
                    steps.setdefault(int(q[1]), q[3] if len(q) > 3 else '?')
            i += 2
        elif argv[i] == '--out' and i + 1 < len(argv):
            out = argv[i + 1]
            i += 2
        else:
            i += 1
    rows = autoname(scan_disc(argv[0]), named, steps)
    text = ''.join('%d\t%s\t%s\n' % r for r in rows)
    if out:
        with open(out, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    print('%d flags named' % len(rows), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
