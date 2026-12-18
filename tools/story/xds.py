"""The .xds text form of a Tiga script: Script model <-> text. Syntax is documented in docs/STORY_MODS.md."""
import json
import os
import re
import struct

import gstext
from tigafmt import Script, FormatError, EXPR_REV, SCOPES_REV, flag_placeholder, floor_placeholder, person_placeholder, THIS_ROOM, battle_placeholder, item_placeholder, species_placeholder, song_placeholder

HERE = os.path.dirname(os.path.abspath(__file__))
FLAG_OPS = {0x81: 'on', 0x82: 'off', 0x83: 'set', 0x84: 'test', 0x85: 'get'}


class Cmds:
    """Class / method names from commands.json (see gen_commands.py)."""

    def __init__(self, path=None):
        j = json.load(open(path or os.path.join(HERE, 'commands.json')))
        self.cls = {int(k): v for k, v in j['classes'].items()}
        self.cls_rev = {v: k for k, v in self.cls.items()}
        self.meth = {}
        self.meth_rev = {}
        for c, ms in j['methods'].items():
            for m, info in ms.items():
                self.meth[(int(c), int(m))] = info
                if info['name']:
                    self.meth_rev[(int(c), info['name'])] = int(m)


        self.meth[(0, 0x100)] = {'name': 'luaCall', 'args': ['str', 'int', 'int', 'int'], 'ret': 'integer', 'calls': ['PortXD_ScriptGlobalExt']}
        self.meth_rev[(0, 'luaCall')] = 0x100

        self.meth[(0, 0x101)] = {'name': 'giftPokemon', 'args': ['int'] * 7, 'ret': 'integer', 'calls': ['PortXD_GiftPokemon']}
        self.meth_rev[(0, 'giftPokemon')] = 0x101
        self.meth[(0, 0x102)] = {'name': 'battleWon', 'args': [], 'ret': 'integer', 'calls': ['PortXD_BattleWon']}
        self.meth_rev[(0, 'battleWon')] = 0x102

        self.meth[(0, 0x103)] = {'name': 'giftShadow', 'args': ['int', 'int'], 'ret': 'integer', 'calls': ['PortXD_GiftShadow']}
        self.meth_rev[(0, 'giftShadow')] = 0x103
        self.meth[(0, 0x104)] = {'name': 'wildBattle', 'args': ['int', 'int', 'int'], 'ret': 'integer', 'calls': ['PortXD_WildRowOfSpot']}
        self.meth_rev[(0, 'wildBattle')] = 0x104

    def cname(self, c):
        return self.cls.get(c, 'c%d' % c)

    def mname(self, c, m):
        info = self.meth.get((c, m))
        return info['name'] if info and info['name'] else 'm0x%x' % m

    def parse(self, text):
        if '.' not in text:
            raise FormatError('method must be Class.name: ' + text)
        cn, mn = text.split('.', 1)
        if cn in self.cls_rev:
            c = self.cls_rev[cn]
        elif re.fullmatch(r'c\d+', cn):
            c = int(cn[1:])
        else:
            raise FormatError('unknown class ' + cn)
        if (c, mn) in self.meth_rev:
            return c, self.meth_rev[(c, mn)]
        if re.fullmatch(r'm0x[0-9a-fA-F]+', mn):
            return c, int(mn[1:], 16)
        if re.fullmatch(r'm\d+', mn):
            return c, int(mn[1:])
        raise FormatError('unknown method %s (use %s.m0xNN for a raw id)' % (text, cn))


_flags = None


def flag_names():
    global _flags
    if _flags is None:
        _flags = {}
        p = os.path.join(HERE, 'flags.json')
        if os.path.exists(p):
            _flags = {int(k): v for k, v in json.load(open(p)).items()}
    return _flags


_game_flags = None


def game_flag_names():
    """The game's own story flags by name: games/xd/data/story_flag_names.txt, lines `number NAME what it means` (the same file the
    game's Lua uses: FLAG.NAME). Returns (name -> number, number -> name)."""
    global _game_flags
    if _game_flags is None:
        by_name, by_num = {}, {}
        p = os.path.join(HERE, '..', '..', 'games', 'xd', 'data', 'story_flag_names.txt')
        if os.path.exists(p):
            for line in open(p, encoding='utf-8'):
                w = line.split()
                if len(w) >= 2 and not w[0].startswith('#') and w[0].isdigit() and re.fullmatch(r'[A-Z][A-Z0-9_]*', w[1]):
                    by_name[w[1]] = int(w[0])
                    by_num.setdefault(int(w[0]), w[1])
        extra = os.environ.get('XD_FLAG_NAMES')
        if extra and os.path.exists(extra):
            for line in open(extra, encoding='utf-8'):
                w = line.split()
                if len(w) >= 2 and not w[0].startswith('#') and w[0].isdigit() and re.fullmatch(r'[A-Z_][A-Z0-9_]*', w[1]) and w[1] not in by_name:
                    by_name[w[1]] = int(w[0])
                    by_num.setdefault(int(w[0]), w[1])
        _game_flags = (by_name, by_num)
    return _game_flags


def use_flag_names_file(path):
    """Use a names file made by `xdscript.py flagnames` (lines `number NAME ...`) for flag game.NAME."""
    global _game_flags
    os.environ['XD_FLAG_NAMES'] = path
    _game_flags = None



def f32_text(bits):
    x = struct.unpack('>f', struct.pack('>I', bits))[0]
    if x != x or x in (float('inf'), float('-inf')):
        return '0x%08x' % bits
    for n in range(1, 10):
        t = '%.*g' % (n, x)
        if struct.unpack('>I', struct.pack('>f', float(t)))[0] == bits:
            break
    else:
        return '0x%08x' % bits
    if re.fullmatch(r'-?\d+', t):
        t += '.0'
    return t


def int_text(v):
    v &= 0xFFFFFFFF
    s = v - (1 << 32) if v >= 0x80000000 else v
    if 0 <= s < 0x10000 or -0x10000 < s < 0:
        return str(s)
    return str(s) if s < 0 else '0x%x' % v


def str_text(b):
    out = ['"']
    for c in b:
        ch = chr(c)
        if ch in '"\\':
            out.append('\\' + ch)
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\t':
            out.append('\\t')
        elif 32 <= c < 127:
            out.append(ch)
        else:
            out.append('\\x%02x' % c)
    out.append('"')
    return ''.join(out)


def elem_text(e):
    t, f, v = e
    if f == 0 and t == 1:
        return 'int ' + int_text(v)
    if f == 0 and t == 2:
        return 'float ' + f32_text(v)
    return 'raw(%d, %d, 0x%08x)' % (t, f, v)



def write_text(s, cmds, name='script', texts=None, gvar_names=False):
    L = ['; Pokemon XD room script (Tiga bytecode) as text, made by xdscript.py. Format: docs/STORY_MODS.md',
         'xds 1', 'script ' + name, 'ftbl_id 0x%08x' % s.ftbl_id, '']
    if s.gvars:
        L.append('; global variables: initial (type, flags, value)')
        for i, g in enumerate(s.gvars):
            L.append('global %d = %s' % (i, elem_text(g)))
        L.append('')
    if s.people:
        L.append('; people / objects of the room: (group, object)')
        for i, p in enumerate(s.people):
            L.append('people %d = (0x%x, 0x%x)' % ((i,) + tuple(p)))
        L.append('')
    for i, a in enumerate(s.arrays):
        extra = ''
        for k, key in (('r9', 'rsv9'), ('iter', 'iter'), ('idx', 'idx'), ('rc', 'rsvC')):
            if a[k]:
                extra += ' %s=%d' % (key, a[k])
        L.append('array %d flag=%d%s = [%s]' % (i, a['flag'], extra, ', '.join(elem_text(e) for e in a['elems'])))
    if s.arrays:
        L.append('')
    items = s.items
    people = s.people
    for n, it in enumerate(items):
        if it[0] == 'func':
            if n:
                L.append('')
            L.append('func ' + it[1])
        elif it[0] == 'label':
            L.append('  %s:' % it[1])
        else:
            m, a = it[1], it[2]
            txt, com = _op_text(m, a, cmds, people), _comment(items, n, cmds, people, texts)
            L.append('    ' + txt + (('  ; ' + com) if com else ''))
    text = '\n'.join(L) + '\n'
    if gvar_names:
        import gvarnames
        text = gvarnames.apply(text, gvarnames.analyse(text))
    return text


def _op_text(m, a, cmds, people):
    if m == '.word':
        return '.word 0x%08x' % a[0]
    if m == 'push.int':
        return 'push.int ' + int_text(a[0])
    if m == 'push.float':
        return 'push.float ' + f32_text(a[0])
    if m == 'push.imm':
        return 'push.imm %d, 0x%08x' % tuple(a)
    if m == 'push.str':
        return 'push.str ' + str_text(a[0])
    if m == 'push.vec':
        return 'push.vec (%s)' % ', '.join(f32_text(x) for x in a[0])
    if m in ('load', 'store', 'loadref'):
        return '%s %s[%d]' % (m, a[0], a[1])
    if m == 'storev':
        return 'storev.%d %s[%d]' % (a[0], a[1], a[2])
    if m == 'method':
        return 'method %s.%s' % (cmds.cname(a[0]), cmds.mname(a[0], a[1]))
    if m in ('call', 'jmp', 'jz', 'jnz'):
        return '%s %s' % (m, a[0])
    if m == 'expr':
        return 'expr ' + a[0]
    return ' '.join([m] + [str(x) for x in a]) if a else m


def _simple(it, people):
    """Text of the value a one-value producer pushes, else None."""
    if it[0] != 'op':
        return None
    m, a = it[1], it[2]
    if m == 'push.int':
        return int_text(a[0])
    if m == 'push.float':
        return f32_text(a[0])
    if m == 'push.str':
        return str_text(a[0])
    if m == 'push.vec':
        return '(%s)' % ', '.join(f32_text(x) for x in a[0])
    if m == 'push.people':
        return 'people%d' % a[0]
    if m in ('load', 'loadref'):
        return '%s%d' % (a[0], a[1])
    return None


def _text_comment(t):
    return 'text: "%s"' % (t if len(t) <= 90 else t[:87] + '...')




_value_names = {}
_NAMED_ARGS = {'Hero.scriptAddItem': (0, 'item'), 'Hero.scriptGetItem': (0, 'item'), 'Hero.scriptHaveItem': (0, 'item'),
               'G.giftPokemon': (0, 'species'), 'G.wildBattle': (1, 'species')}


def set_value_names(names):
    """names: {'item': {number: name}, 'species': {...}, 'move': {...}}"""
    _value_names.clear()
    _value_names.update(names)


def _value_name(method, args):
    spec = _NAMED_ARGS.get(method)
    if spec is None or spec[1] not in _value_names or spec[0] >= len(args) or not re.fullmatch(r'\d+', args[spec[0]]):
        return ''
    n = _value_names[spec[1]].get(int(args[spec[0]]))
    return '= %s %s' % (spec[1], n) if n else ''


def _comment(items, n, cmds, people, texts=None):
    it = items[n]
    m, a = it[1], it[2]
    if m == 'push.int' and texts and a[0] in texts:
        return _text_comment(texts[a[0]])
    if m == 'push.people' and a[0] < len(people):
        return 'group 0x%x object 0x%x' % tuple(people[a[0]])
    if m != 'method':
        return None
    info = cmds.meth.get((a[0], a[1]))
    if not info:
        return None
    nargs = len(info['args'])
    args = []
    for k in range(1, nargs + 1):
        if n - k < 0:
            return None
        v = _simple(items[n - k], people)
        if v is None:
            return None
        args.append(v)
    nm = cmds.mname(a[0], a[1])
    com = '%s.%s(%s)' % (cmds.cname(a[0]), nm, ', '.join(args))
    if texts:
        for v in args:
            if re.fullmatch(r'\d+', v) and int(v) in texts and int(v) >= 100:
                com += '  ' + _text_comment(texts[int(v)]).replace('text:', 'text %s:' % v, 1)
                break
    named = _value_name(cmds.cname(a[0]) + '.' + nm, args)
    if named:
        com += '  ' + named
    if a[0] == 0 and a[1] in FLAG_OPS and args and re.fullmatch(r'-?\d+|0x[0-9a-f]+', args[0]):
        fid = int(args[0], 0)
        label = flag_names().get(fid)
        named = game_flag_names()[1].get(fid)
        com += '  flag %d%s' % (fid, (' = game.%s' % named if named else ' = ' + label) if (named or label) else '')
    return com



TOKEN = re.compile(r'''\s*(?:
    (?P<str>"(?:[^"\\]|\\.)*")|
    (?P<num>[-+]?(?:0[xX][0-9a-fA-F]+|\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+))|
    (?P<word>[A-Za-z_@][\w.@]*)|
    (?P<p>[()\[\],=:])
)''', re.X)


def tokenize(text, ln):
    toks, pos = [], 0
    text = text.rstrip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m or m.end() == pos:
            raise FormatError('line %d: cannot read %r' % (ln, text[pos:pos + 20]))
        pos = m.end()
        for k in ('str', 'num', 'word', 'p'):
            if m.group(k) is not None:
                toks.append((k, m.group(k)))
                break
    return toks


def strip_comment(line):
    q = False
    i = 0
    while i < len(line):
        c = line[i]
        if q:
            if c == '\\':
                i += 1
            elif c == '"':
                q = False
        elif c == '"':
            q = True
        elif c == ';':
            return line[:i]
        i += 1
    return line


def unescape(tok, ln):
    body, out, i = tok[1:-1], bytearray(), 0
    while i < len(body):
        c = body[i]
        if c == '\\':
            i += 1
            e = body[i]
            if e == 'n': out.append(10)
            elif e == 't': out.append(9)
            elif e in '"\\': out.append(ord(e))
            elif e == 'x': out.append(int(body[i + 1:i + 3], 16)); i += 2
            else: raise FormatError('line %d: bad escape \\%s' % (ln, e))
        else:
            out.extend(c.encode('latin1'))
        i += 1
    return bytes(out)


class Parser:
    def __init__(self, toks, ln):
        self.t, self.i, self.ln = toks, 0, ln

    def err(self, msg):
        raise FormatError('line %d: %s' % (self.ln, msg))

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self, kind=None, val=None):
        if self.i >= len(self.t):
            self.err('unexpected end of line')
        k, v = self.t[self.i]
        if (kind and k != kind) or (val and v != val):
            self.err('expected %s, found %r' % (val or kind, v))
        self.i += 1
        return v

    def end(self):
        if self.i < len(self.t):
            self.err('unexpected %r' % (self.t[self.i][1],))

    def integer(self):
        v = self.take('num')
        try:
            return int(v, 0)
        except ValueError:
            self.err('integer expected: ' + v)

    def u32(self):
        v = self.integer()
        if not -0x80000000 <= v <= 0xFFFFFFFF:
            self.err('number out of 32-bit range: %d' % v)
        return v & 0xFFFFFFFF

    def f32bits(self):
        v = self.take('num')
        if re.fullmatch(r'[-+]?0[xX][0-9a-fA-F]+', v) and not v.startswith('-'):
            return int(v, 16) & 0xFFFFFFFF
        try:
            return struct.unpack('>I', struct.pack('>f', float(v)))[0]
        except (OverflowError, ValueError):
            self.err('bad float ' + v)

    def elem(self):
        w = self.take('word')
        if w == 'int':
            return (1, 0, self.u32())
        if w == 'float':
            return (2, 0, self.f32bits())
        if w == 'raw':
            self.take('p', '(')
            t = self.integer(); self.take('p', ','); f = self.integer(); self.take('p', ',')
            v = self.u32(); self.take('p', ')')
            return (t, f, v)
        self.err('expected int, float or raw(...), found ' + w)


def unescape_text(tok, ln):
    body, out, i = tok[1:-1], [], 0
    while i < len(body):
        c = body[i]
        if c == '\\':
            i += 1
            e = body[i:i + 1]
            if e == 'n': out.append('\n')
            elif e == 't': out.append('\t')
            elif e in ('"', '\\'): out.append(e)
            else: raise FormatError('line %d: bad escape \\%s in a text (a line break is {00})' % (ln, e))
        else:
            out.append(c)
        i += 1
    return ''.join(out)


ZONE_CALL = re.compile(r'^\s*zone\s+@([A-Za-z][A-Za-z0-9_]{0,39})\s*(?:;.*)?$')
LUA_CALL = re.compile(r'^\s*lua\s+"([A-Za-z0-9_]{1,60})"((?:\s+-?(?:0x[0-9A-Fa-f]+|\d+))*)\s*(?:;.*)?$')


NAME = r'@[A-Za-z][A-Za-z0-9_]{0,39}'
REF = r'(?:%s|-?(?:0x[0-9A-Fa-f]+|\d+))' % NAME
BATTLE_LINE = re.compile(r'^\s*trainer_battle\s+(%s)\s*(?:;.*)?$' % REF)
GIVE_ITEM_LINE = re.compile(r'^\s*give_item\s+(%s)\s+(\d+)(?:\s+on_full\s+([A-Za-z_][A-Za-z0-9_]*))?\s*(?:;.*)?$' % REF)
GIVE_MON_LINE = re.compile(r'^\s*give_pokemon\s+(%s)\s+(\d+)((?:\s+\d+){0,4})(\s+party_only)?(?:\s+on_full\s+([A-Za-z_][A-Za-z0-9_]*))?(?:\s+on_pc\s+([A-Za-z_][A-Za-z0-9_]*))?\s*(?:;.*)?$' % REF)
GIVE_SHADOW_LINE = re.compile(r'^\s*give_shadow_pokemon\s+(\d+)(?:\s+level\s+(\d+))?(?:\s+on_full\s+([A-Za-z_][A-Za-z0-9_]*))?(?:\s+on_have\s+([A-Za-z_][A-Za-z0-9_]*))?\s*(?:;.*)?$')
WILD_LINE = re.compile(r'^\s*wild_battle\s+([123])\s+(%s)\s+(\d+)\s*(?:;.*)?$' % REF)
BATTLE_WON_LINE = re.compile(r'^\s*battle_won\s*(?:;.*)?$')


def _ref(kind, ref):
    """`@name` -> the statement that pushes the mod's own row's stand-in; a number -> push.int."""
    return ['%s %s' % (kind, ref)] if ref.startswith('@') else ['push.int %s' % ref]


def _compare(label, value, op='eq'):
    return ['load reg[0]', 'push.int %s' % value, 'expr %s' % op, 'jnz %s' % label]


def story_statement(raw):
    """The instructions of one of the story tool's own statements (trainer_battle, give_item, give_pokemon, battle_won), or None.
    The game's commands: Fight.scriptEncount (the game's own trainer battle: fade, "lost a must-win battle" handling), Hero.scriptAddItem,
    the port's global command 0x101 (a gift of any species) and 0x102 (did the player win). The answer is in reg[0]."""
    m = BATTLE_LINE.match(raw)
    if m:
        return ['push.int 0', 'push.int 1'] + _ref('battle', m.group(1)) + ['loadref preset[42]', 'method Fight.scriptEncount', 'pop 4']
    m = GIVE_ITEM_LINE.match(raw)
    if m:
        count = int(m.group(2))
        if count < 1:
            raise FormatError('give_item: the count must be 1 or more (the game\'s own command returns garbage for 0)')
        out = ['push.int %d' % count] + _ref('item', m.group(1)) + ['loadref preset[43]', 'method Hero.scriptAddItem', 'pop 3']
        if m.group(3):
            out += _compare(m.group(3), 0, 'ne')
        return out
    m = GIVE_MON_LINE.match(raw)
    if m:
        level = int(m.group(2))
        moves = [int(x) for x in m.group(3).split()]
        if not 1 <= level <= 100:
            raise FormatError('give_pokemon: the level must be 1 to 100')
        moves += [0] * (4 - len(moves))
        out = ['push.int %d' % (1 if m.group(4) else 0)] + ['push.int %d' % mv for mv in reversed(moves)] + ['push.int %d' % level]
        out += _ref('species', m.group(1)) + ['method G.giftPokemon', 'pop 7']
        if m.group(5):
            out += _compare(m.group(5), -2)
        if m.group(6):
            out += _compare(m.group(6), -1)
        return out
    m = GIVE_SHADOW_LINE.match(raw)
    if m:
        level = int(m.group(2)) if m.group(2) else 0
        if m.group(2) is not None and not 1 <= level <= 100:
            raise FormatError('give_shadow_pokemon: the level must be 1 to 100 (or left out: its own level)')
        out = ['push.int %d' % level, 'push.int %s' % m.group(1), 'method G.giftShadow', 'pop 2']
        if m.group(3):
            out += _compare(m.group(3), -2)
        if m.group(4):
            out += _compare(m.group(4), -4)
        return out
    m = WILD_LINE.match(raw)
    if m:
        level = int(m.group(3))
        if not 1 <= level <= 100:
            raise FormatError('wild_battle: the level must be 1 to 100')
        return ['push.int %d' % level] + _ref('species', m.group(2)) + ['push.int %s' % m.group(1), 'method G.wildBattle', 'pop 3']
    if BATTLE_WON_LINE.match(raw):
        return ['method G.battleWon']
    return None


def expanded_lines(text):
    """(line number, text) of every line; `lua "name" a b c` (up to three whole numbers, 0 for the rest) becomes the instructions of a
    call of the mod's Lua function story_function("name", ...): the game's global command 0x100, which always takes the name and
    three numbers. The answer is in reg[0]. Also returns the names called."""
    out, names, zones = [], [], []
    for ln, raw in enumerate(text.splitlines(), 1):
        try:
            st = story_statement(raw)
        except FormatError as e:
            raise FormatError('line %d: %s' % (ln, e))
        if st is not None:
            for piece in st:
                out.append((ln, piece))
            continue
        z = ZONE_CALL.match(raw)
        if z:
            if z.group(1) not in zones:
                zones.append(z.group(1))
            for piece in ('push.int 0', 'push.int 0', 'push.int 0', 'push.str "zone:%s"' % z.group(1), 'method G.luaCall', 'pop 4'):
                out.append((ln, piece))
            continue
        m = LUA_CALL.match(raw)
        if not m:
            out.append((ln, raw))
            continue
        nums = m.group(2).split()
        if len(nums) > 3:
            raise FormatError('line %d: lua "%s": at most three numbers (the function gets a, b, c)' % (ln, m.group(1)))
        nums += ['0'] * (3 - len(nums))
        names.append(m.group(1))
        for piece in ('push.int %s' % nums[2], 'push.int %s' % nums[1], 'push.int %s' % nums[0],
                      'push.str "%s"' % m.group(1), 'method G.luaCall', 'pop 4'):
            out.append((ln, piece))
    return out, names, zones


def parse_text(text, cmds):
    import gvarnames
    text = gvarnames.strip(text)
    lines, lua_names, zone_names = expanded_lines(text)
    s = Script()
    s.lua_calls = lua_names
    s.floors = []
    s.refs_battle, s.refs_item, s.refs_species, s.refs_song = {}, {}, {}, {}
    s.persons = {}
    s.zones = zone_names
    pending_people = []
    s.newroom = None
    s.flags = {}
    s.texts = []
    targets = []
    pending = []
    seen_hdr = False
    for ln, raw in lines:
        line = strip_comment(raw).strip()
        if not line:
            continue
        if line.split()[0] == 'script':
            continue
        toks = tokenize(line, ln)
        p = Parser(toks, ln)
        w = p.take()
        kind = toks[0][0]
        if w == 'xds':
            if p.integer() != 1:
                p.err('unsupported xds version')
            seen_hdr = True
        elif w == 'script':
            pass
        elif w == 'ftbl_id':
            s.ftbl_id = p.u32()
        elif w == 'global':
            i = p.integer(); p.take('p', '=')
            if i != len(s.gvars):
                p.err('globals must be numbered 0,1,2... in order (expected %d)' % len(s.gvars))
            s.gvars.append(p.elem())
        elif w == 'people':
            i = p.integer(); p.take('p', '=')
            if i != len(s.people):
                p.err('people must be numbered in order (expected %d)' % len(s.people))
            p.take('p', '(')
            g = p.u32(); p.take('p', ','); o = p.u32(); p.take('p', ')')
            s.people.append((g, o))
        elif w == 'person':
            nm = p.take('word')
            if not re.fullmatch(r'@[A-Za-z][A-Za-z0-9_]{0,39}', nm):
                p.err('a person of the mod is written person @name (letters, digits, _; up to 40)')
            if nm[1:] in s.persons:
                p.err('person %s is declared twice' % nm)
            s.persons[nm[1:]] = len(s.people)
            s.people.append((THIS_ROOM, person_placeholder(nm[1:])))
        elif w == 'array':
            i = p.integer()
            if i != len(s.arrays):
                p.err('arrays must be numbered in order (expected %d)' % len(s.arrays))
            a = dict(flag=0, r9=0, iter=0, idx=0, rc=0, elems=[])
            keys = {'flag': 'flag', 'rsv9': 'r9', 'iter': 'iter', 'idx': 'idx', 'rsvC': 'rc'}
            while p.peek() != ('p', '='):
                k = p.take('word'); p.take('p', '=')
                if k not in keys:
                    p.err('unknown array option ' + k)
                a[keys[k]] = p.integer()
            p.take('p', '='); p.take('p', '[')
            if p.peek() != ('p', ']'):
                while True:
                    a['elems'].append(p.elem())
                    if p.peek() == ('p', ','):
                        p.take(); continue
                    break
            p.take('p', ']')
            s.arrays.append(a)
        elif w == 'text':
            nm = p.take('word')
            if not nm.startswith('@') or len(nm) < 2:
                p.err('a text is declared as: text @name "words"')
            if any(t[0] == nm for t in s.texts):
                p.err('text %s is declared twice' % nm)
            body = unescape_text(p.take('str'), ln)
            try:
                gstext.encode(body)
            except ValueError as e:
                p.err('text %s: %s' % (nm, e))
            s.texts.append((nm, body, ln))
        elif w == 'flag' and str(p.peek()[1] or '').startswith('game.'):
            nm = p.take('word')
            by_name = game_flag_names()[0]
            if nm[5:] not in by_name:
                p.err('the game has no story flag named %s in games/xd/data/story_flag_names.txt (known: %s); write its number with push.int '
                      'instead' % (nm, ', '.join('game.' + n for n in sorted(by_name)) or 'none yet'))
            s.items.append(('op', 'push.int', [by_name[nm[5:]]]))
        elif w in ('flag', 'flagbits'):
            nm = p.take('word')
            if not re.fullmatch(r'@[A-Za-z][A-Za-z0-9_]{0,39}', nm):
                p.err('a story flag is written %s @name (letters, digits, _; up to 40)' % w)
            bits = s.flags.setdefault(nm[1:], 1)
            if w == 'flagbits':
                bits = p.integer()
                if not 1 <= bits <= 16:
                    p.err('flagbits: 1 to 16 bits')
                s.flags[nm[1:]] = bits
            else:
                s.items.append(('op', 'push.int', [flag_placeholder(nm[1:])]))
        elif w == 'floor':
            nm = p.take('word')
            if not re.fullmatch(r'@[A-Za-z][A-Za-z0-9_]{0,39}', nm):
                p.err('a room of the mod is written floor @name (letters, digits, _; up to 40)')
            if nm[1:] not in s.floors:
                s.floors.append(nm[1:])
            s.items.append(('op', 'push.int', [floor_placeholder(nm[1:])]))
        elif w in ('battle', 'item', 'species', 'song'):
            nm = p.take('word')
            if not re.fullmatch(r'@[A-Za-z][A-Za-z0-9_]{0,39}', nm):
                p.err('a %s of the mod is written %s @name (letters, digits, _; up to 40)' % (w, w))
            getattr(s, 'refs_' + w).setdefault(nm[1:], ln)
            mk = {'battle': battle_placeholder, 'item': item_placeholder, 'species': species_placeholder, 'song': song_placeholder}[w]
            s.items.append(('op', 'push.int', [mk(nm[1:])]))
        elif w == 'newroom':
            nm = p.take('word')
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', nm):
                p.err('newroom <name>: letters, digits, _; up to 40')
            s.newroom = nm
        elif w == 'func':
            s.items.append(('func', p.take('word')))
        elif toks[-1] == ('p', ':') and len(toks) == 2:
            s.items.append(('label', w))
            continue
        else:
            try:
                op = _parse_op(w, p, cmds)
            except FormatError as e:
                if not str(e).startswith('line '):
                    raise FormatError('line %d: %s' % (ln, e))
                raise
            if op[0] in ('call', 'jmp', 'jz', 'jnz') and isinstance(op[1][0], str):
                targets.append((op[1][0], ln, op[0]))
            if op[0] == 'push.people' and isinstance(op[1][0], str):
                pending_people.append((len(s.items), op[1][0], ln))
                op = ('push.people', [0])
            if op[0] == 'push.int' and isinstance(op[1][0], str):
                pending.append((len(s.items), op[1][0], ln))
                op = ('push.int', [0])
            s.items.append(('op',) + op)
        p.end()
    if not seen_hdr:
        raise FormatError('missing "xds 1" header line')
    known = {it[1] for it in s.items if it[0] in ('func', 'label')}
    for name, ln, op in targets:
        if name not in known:
            raise FormatError('line %d: %s %s: no function or label of that name in this script' % (ln, op, name))
    for idx, nm, ln in pending_people:
        if nm not in s.persons:
            raise FormatError('line %d: unknown person %s (declare it: person %s)' % (ln, nm, nm))
        s.items[idx] = ('op', 'push.people', [s.persons[nm]])
    names = {t[0]: gstext.TEXT_BASE + i for i, t in enumerate(s.texts)}
    for idx, nm, ln in pending:
        if nm not in names:
            raise FormatError('line %d: unknown text %s (declare it: text %s "words")' % (ln, nm, nm))
        s.items[idx] = ('op', 'push.int', [names[nm]])
    return s


def _target(p):
    w = p.take('word')
    if w.startswith('@'):
        return ('@', int(w[1:]))
    return w


def _parse_op(w, p, cmds):
    if w == '.word':
        return '.word', [p.u32()]
    if w in ('nop', 'return', 'end'):
        return w, []
    if w == 'line':
        return 'line', [p.integer()]
    if w == 'expr':
        k, v = p.t[p.i] if p.i < len(p.t) else (None, None)
        if k == 'num':
            p.i += 1
            n = int(v, 0)
            names = {b: a for a, b in EXPR_REV.items()}
            if n not in names:
                p.err('unknown expr code')
            return 'expr', [names[n]]
        v = p.take('word')
        if v not in EXPR_REV:
            p.err('unknown expr %s (%s)' % (v, ', '.join(EXPR_REV)))
        return 'expr', [v]
    if w == 'push.int':
        if p.peek()[0] == 'word' and p.peek()[1].startswith('@'):
            return w, [p.take('word')]
        return w, [p.u32()]
    if w == 'push.float':
        return w, [p.f32bits()]
    if w == 'push.imm':
        t = p.integer(); p.take('p', ','); return w, [t, p.u32()]
    if w == 'push.str':
        return w, [unescape(p.take('str'), p.ln)]
    if w == 'push.vec':
        p.take('p', '(')
        v = [p.f32bits()]
        for _ in range(2):
            p.take('p', ','); v.append(p.f32bits())
        p.take('p', ')')
        return w, [tuple(v)]
    if w == 'push.people':
        if p.peek()[0] == 'word' and p.peek()[1].startswith('@'):
            return w, [p.take('word')[1:]]
        return w, [p.integer()]
    if w == 'push.type':
        t = p.integer(); p.take('p', ','); return w, [t, p.integer()]
    if w in ('load', 'store', 'loadref') or w.startswith('storev.'):
        sub = None
        if w.startswith('storev.'):
            sub = int(w[7:]); w = 'storev'
        sc = p.take('word')
        if sc not in SCOPES_REV and not re.fullmatch(r'scope\d+', sc):
            p.err('unknown scope ' + sc)
        p.take('p', '['); idx = p.integer(); p.take('p', ']')
        return (w, [sub, sc, idx]) if sub is not None else (w, [sc, idx])
    if w in ('pop', 'reserve', 'cleartop'):
        return w, [p.integer()]
    if w in ('call', 'jmp', 'jz', 'jnz'):
        return w, [_target(p)]
    if w == 'method':
        c, m = cmds.parse(p.take('word'))
        return w, [c, m]
    p.err('unknown instruction ' + w)
