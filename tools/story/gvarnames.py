"""Names for a script's own variables (`gvar N`), made from the script itself.

A room script has a few variables of its own (`load gvar[0]`, `store gvar[0]`). They have no names in the game. This guesses one for each from how
the script uses it, the way flagnames.py does for the story flags:

  GV<N>_<WHAT>   where WHAT is the call the variable is mostly handed to (Floor.eventCtrlDoor -> EVENTCTRLDOOR), or the function that sets it
                 first, or UNUSED.

Every name comes with a meaning line that starts with "check:" - the names are GUESSES made from the script's own text; read the meaning before
relying on one. Nothing of the game is stored: the names are made every time from your disc's script (or from your own decompiled copy).

  gvarnames.py <script.bin | script.xds>... [--out file]     one line per variable: room<TAB>N<TAB>NAME<TAB>meaning
  xdscript.py decompile <script.bin> <out.xds> --gvar-names   writes `gvarname N NAME` lines and `gvar[NAME]` in the code
  (the compiler reads `gvarname N NAME` and `gvar[NAME]`; the bytes come out the same)
"""
import os
import re
import sys
import collections

USE = re.compile(r'^\s*(load|loadref|store)\s+gvar\[(\d+)\]')
FUNC = re.compile(r'^func\s+(\S+)')
METHOD = re.compile(r'^\s*method\s+(\S+)')
GLOBAL = re.compile(r'^global\s+(\d+)\s*=\s*(.*)$')


def analyse(text):
    """{N: (NAME, meaning)} for every variable of the script `text` (an .xds text) that is declared or used."""
    func = '?'
    init, sets, reads, feeds = {}, collections.OrderedDict(), collections.OrderedDict(), collections.OrderedDict()
    pending = []
    for raw in text.splitlines():
        line = raw.split(';', 1)[0].rstrip()
        m = GLOBAL.match(line)
        if m:
            init[int(m.group(1))] = m.group(2).strip()
            continue
        m = FUNC.match(line)
        if m:
            func = m.group(1)
            pending = []
            continue
        m = USE.match(line)
        if m:
            n = int(m.group(2))
            if m.group(1) == 'store':
                sets.setdefault(n, [])
                if func not in sets[n]:
                    sets[n].append(func)
            else:
                reads.setdefault(n, [])
                if func not in reads[n]:
                    reads[n].append(func)
                pending.append(n)
            continue
        m = METHOD.match(line)
        if m:
            for n in pending:
                feeds.setdefault(n, collections.Counter())[m.group(1)] += 1
            pending = []
    out = {}
    for n in sorted(set(init) | set(sets) | set(reads)):
        if n in feeds:
            what = feeds[n].most_common(1)[0][0].split('.')[-1]
        elif n in sets:
            what = sets[n][0]
        else:
            what = 'UNUSED'
        what = re.sub(r'[^A-Za-z0-9]+', '_', what).strip('_').upper() or 'UNUSED'
        name = 'GV%d_%s' % (n, what)
        parts = ['check: a guess from the script itself']
        parts.append('starts as %s' % init[n] if n in init else 'no starting value is declared')
        parts.append('set in %s' % ', '.join(sets[n]) if n in sets else 'never set by the script')
        parts.append('read in %s' % ', '.join(reads[n]) if n in reads else 'never read')
        if n in feeds:
            parts.append('handed to %s' % ', '.join(sorted(feeds[n])))
        out[n] = (name, '; '.join(parts))
    return out


def apply(text, names):
    """The decompiled text with `gvarname N NAME` lines under the script header and gvar[N] written as gvar[NAME] (names: from analyse)."""
    if not names:
        return text
    lines = text.split('\n')
    at = next((i for i, l in enumerate(lines) if l.startswith('ftbl_id')), 2) + 1
    block = ['', '; names for the script\'s own variables: GUESSES made from how the script uses them - check each meaning']
    for n, (name, meaning) in names.items():
        block.append('; %s' % meaning)
        block.append('gvarname %d %s' % (n, name))
    body = '\n'.join(lines[at:])
    body = re.sub(r'gvar\[(\d+)\]', lambda m: 'gvar[%s]' % names[int(m.group(1))][0] if int(m.group(1)) in names else m.group(0), body)
    return '\n'.join(lines[:at] + block + [body])


def strip(text):
    """Before compiling: `gvarname N NAME` lines are taken out (kept as empty lines, so line numbers stay) and gvar[NAME] becomes gvar[N]."""
    names = {}
    out = []
    for raw in text.split('\n'):
        m = re.match(r'^\s*gvarname\s+(\d+)\s+([A-Za-z_][A-Za-z0-9_]*)\s*(;.*)?$', raw)
        if m:
            names[m.group(2)] = int(m.group(1))
            out.append('')
        else:
            out.append(raw)
    if not names:
        return text
    return re.sub(r'gvar\[([A-Za-z_][A-Za-z0-9_]*)\]', lambda m: 'gvar[%d]' % names[m.group(1)] if m.group(1) in names else m.group(0), '\n'.join(out))


def main(argv):
    out = None
    files = []
    i = 0
    while i < len(argv):
        if argv[i] == '--out':
            out = argv[i + 1]
            i += 2
        else:
            files.append(argv[i])
            i += 1
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import tigafmt
    import xds
    cmds = xds.Cmds()
    lines = []
    for f in files:
        room = os.path.splitext(os.path.basename(f))[0]
        if f.endswith('.bin'):
            text = xds.write_text(tigafmt.parse_bin(open(f, 'rb').read()), cmds, room)
        else:
            text = open(f, encoding='utf-8').read()
        for n, (name, meaning) in analyse(text).items():
            lines.append('%s\t%d\t%s\t%s' % (room, n, name, meaning))
    data = '\n'.join(lines) + '\n'
    if out:
        open(out, 'w', encoding='utf-8', newline='\n').write(data)
        print('%d variable name(s) of %d script(s) -> %s' % (len(lines), len(files), out))
    else:
        sys.stdout.write(data)


if __name__ == '__main__':
    main(sys.argv[1:])
