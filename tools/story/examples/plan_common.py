"""Shared by the story examples whose rooms are built on the player's PC by a make script (battle_tower.py, safari_zone.py): the plan files
(make/<room>.plan) hold the instructions a room's script gets, one per line; this turns a piece of the story tool's text into them."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MARKER_BASE = 1000000
OWN_SENTINEL = MARKER_BASE - 128


def plan_ops(text):
    """The instructions of a piece of the story tool's text, one per line in the plan files the make step reads (tools/story/xds.py's
    primitives, numbers for names): `push.int N|@text`, `push.float BITS`, `push.str TEXT`, `load|loadref SCOPE INDEX` (INDEX may be
    P+n: a person added by the room, n from 0), `method CLASS METHOD`, `pop|reserve|cleartop N`, `return`, `expr N`, `jz|jmp|call NAME`, (make interface 3) `store SCOPE INDEX`, `jnz NAME`,
    `NAME:` (a label), `func NAME`, `floor ROOM`."""
    import re
    import struct
    sys.path.insert(0, os.path.join(HERE, '..'))
    import xds
    import tigafmt
    cmds = xds.Cmds()
    out = []
    lines, _, _ = xds.expanded_lines(text)
    for _, raw in lines:
        line = raw.strip() if 'push.str' in raw else raw.split(';')[0].strip()
        if not line:
            continue
        w, _, rest = line.partition(' ')
        rest = rest.strip()
        if w.endswith(':') and not rest:
            out.append(w)
        elif w == 'func':
            out.append('func ' + rest)
        elif w == 'push.int':
            out.append('push.int ' + rest)
        elif w == 'push.float':
            out.append('push.float %d' % struct.unpack('>I', struct.pack('>f', float(rest)))[0])
        elif w == 'push.str':
            m = re.fullmatch(r'"([^"\\]*)"', rest)
            if not m:
                sys.exit('plan_ops: unexpected string ' + rest)
            out.append('push.str ' + m.group(1))
        elif w in ('load', 'loadref', 'store'):
            m = re.fullmatch(r'(arg|reg|preset)\[(-?\d+)\]', rest)
            if not m:
                sys.exit('plan_ops: unexpected ' + line)
            n = int(m.group(2))
            idx = 'P+%d' % (n - MARKER_BASE) if n >= MARKER_BASE else str(n)
            out.append('%s %s %s' % (w, tigafmt.SCOPES_REV[m.group(1)], idx))
        elif w == 'method':
            c, m = cmds.parse(rest)
            out.append('method %d %d' % (c, m))
        elif w in ('pop', 'reserve', 'cleartop'):
            out.append('%s %d' % (w, int(rest)))
        elif w == 'return':
            out.append('return')
        elif w == 'expr':
            out.append('expr %d' % tigafmt.EXPR_REV[rest])
        elif w in ('jz', 'jnz', 'jmp', 'call'):
            out.append('%s %s' % (w, rest))
        elif w == 'floor':
            out.append('floor ' + rest.lstrip('@'))
        else:
            sys.exit('plan_ops: unexpected instruction ' + line)
    return out
