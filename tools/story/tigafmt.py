"""Binary format of a Tiga (GSscript) room script: bytes <-> Script model. No text here (see xds.py).

File = "TCOD" chunk (16-byte header: tag, size, no, 0) holding sub-chunks, each with a 32-byte header
(tag, size, no, 0, count, u14, id, 0) and a payload padded to 16 bytes. All big-endian. The game reads them in
Tiga::setTpcChank (decomp: src/game/pxdvs/GSAPI/GSScript/tiga.cpp). Order on disc, every script:
  FTBL  count = functions; u14 = offset of the first name; id = a per-script signature (kept as given);
        payload = {code word index, name offset} per function, then the NUL-terminated names.
  HEAD  count = functions; payload = the functions' code word indices again + one 0 word.
  CODE  count = functions; u14 = number of code words (not counting the pad); payload = 4-byte instructions
        (op, a, b:u16); a `push` of type 0/1/2/0x35 is followed by one immediate word.
  GVAR  count = globals; u14 = 8; payload = 8-byte variants (type:u16, flags:u16, value:u32).
  STRG  count = strings; payload = NUL-terminated strings, in order of first use in the code.
  VECT  count = vectors; u14 = 12; payload = x,y,z float32, in order of first use in the code.
  GIRI  count = people; payload = (group, object) u32 pairs.
  ARRY  count = arrays; payload = offset table (from chunk+0x10), then {size, iter, flag, rsv, index, rsv4} +
        size variants per array. Empty: the payload is the single word 0x10 and zeros.
"""
import struct

EXPR = {0x10: 'bnot', 0x11: 'neg', 0x12: 'hexstr', 0x13: 'str', 0x14: 'int', 0x15: 'float', 0x16: 'vx', 0x17: 'vy',
        0x18: 'vz', 0x19: 'zero', 0x20: 'xor', 0x21: 'or', 0x22: 'and', 0x23: 'add', 0x24: 'sub', 0x25: 'mul',
        0x26: 'div', 0x27: 'mod', 0x30: 'eq', 0x31: 'gt', 0x32: 'ge', 0x33: 'lt', 0x34: 'le', 0x35: 'ne'}
EXPR_REV = {v: k for k, v in EXPR.items()}
SCOPES = {0: 'gvar', 1: 'arg', 2: 'reg', 3: 'preset'}
SCOPES_REV = {v: k for k, v in SCOPES.items()}
IMM_TYPES = (0, 1, 2, 0x35)


FLAG_MARK = 0x7E000000
FLOOR_MARK = 0x7D000000
PERSON_MARK = 0x7B000000
BATTLE_MARK = 0x7A000000
ITEM_MARK = 0x79000000
SPECIES_MARK = 0x78000000
SONG_MARK = 0x77000000
THIS_ROOM = 0x7C000000


def flag_placeholder(name):
    """The stand-in number a script holds for a story flag the mod names (`flag @name`); the game puts the flag's id in its
    place when mods load. Same as Tiga_FlagPlaceholder in engine/formats/tiga_check.c: FNV-1a 32 of the name's bytes, h ^ h >> 24,
    low 24 bits, 0x7E in front."""
    h = 2166136261
    for c in name.encode('utf-8'):
        h = ((h ^ c) * 16777619) & 0xFFFFFFFF
    return FLAG_MARK | ((h ^ (h >> 24)) & 0xFFFFFF)


def floor_placeholder(name):
    """The stand-in number for a room the mod adds (`floor @name`); the game puts the room's floor number in its place when mods
    load. Same as Tiga_FloorPlaceholder in engine/formats/tiga_check.c: the flag hash with 0x7D in front."""
    return FLOOR_MARK | (flag_placeholder(name) & 0xFFFFFF)


def person_placeholder(name):
    """The stand-in number for a person the mod adds (`person @name`); the game puts the person's number in the room's people list in
    its place when mods load. Same as Tiga_PersonPlaceholder in engine/formats/tiga_check.c: the flag hash with 0x7B in front."""
    return PERSON_MARK | (flag_placeholder(name) & 0xFFFFFF)


def battle_placeholder(name):
    """The stand-in number for a battle the mod adds (`battle @name`); same as Tiga_BattlePlaceholder: the flag hash with 0x7A in front."""
    return BATTLE_MARK | (flag_placeholder(name) & 0xFFFFFF)


def item_placeholder(name):
    """The stand-in for an item the mod adds (`item @name`); same as Tiga_ItemPlaceholder: the flag hash with 0x79 in front."""
    return ITEM_MARK | (flag_placeholder(name) & 0xFFFFFF)


def species_placeholder(name):
    """The stand-in for a Pokemon the mod adds (`species @name`); same as Tiga_SpeciesPlaceholder: the flag hash with 0x78 in front."""
    return SPECIES_MARK | (flag_placeholder(name) & 0xFFFFFF)


def song_placeholder(name):
    """The stand-in for a song the mod adds (`song @name`, sounds/songs.json); same as Tiga_SongPlaceholder: the flag hash with 0x77 in front."""
    return SONG_MARK | (flag_placeholder(name) & 0xFFFFFF)


def scope_num(name):
    if name in SCOPES_REV:
        return SCOPES_REV[name]
    if name.startswith('scope') and name[5:].isdigit():
        return int(name[5:])
    raise FormatError('unknown scope ' + name)


class FormatError(Exception):
    pass


class Script:
    def __init__(self):
        self.ftbl_id = 0
        self.gvars = []
        self.people = []
        self.arrays = []
        self.items = []


def _chunks(b):
    if len(b) < 16 or b[:4] != b'TCOD':
        raise FormatError('not a TCOD script')
    size = struct.unpack_from('>I', b, 4)[0]
    if size != len(b):
        raise FormatError('TCOD size %d != file size %d' % (size, len(b)))
    p, out = 16, {}
    while p < size:
        tag, sz, no, unk, cnt, u14, cid, u1c = struct.unpack_from('>4sIIIIIII', b, p)
        if sz < 0x20 or p + sz > size or no or unk or u1c:
            raise FormatError('bad chunk at %#x' % p)
        out[tag.decode('latin1')] = dict(count=cnt, u14=u14, id=cid, data=b[p + 0x20:p + sz])
        p += sz
    return out


def _signed16(v):
    return v - 0x10000 if v >= 0x8000 else v


def parse_bin(b):
    ch = _chunks(b)
    for t in ('FTBL', 'HEAD', 'CODE', 'GVAR', 'STRG', 'VECT', 'GIRI', 'ARRY'):
        if t not in ch:
            raise FormatError('missing chunk ' + t)
    s = Script()
    s.ftbl_id = ch['FTBL']['id']
    g = ch['GVAR']
    s.gvars = [struct.unpack_from('>HHI', g['data'], i * 8) for i in range(g['count'])]
    p = ch['GIRI']
    s.people = [struct.unpack_from('>II', p['data'], i * 8) for i in range(p['count'])]
    s.arrays = _parse_arrays(ch['ARRY'])
    ft = ch['FTBL']
    funcs = []
    for i in range(ft['count']):
        idx, off = struct.unpack_from('>II', ft['data'], i * 8)
        o = off - 0x20
        funcs.append((ft['data'][o:ft['data'].index(b'\0', o)].decode('latin1'), idx))
    s.items = _decode_code(ch['CODE']['data'], ch['CODE']['u14'], funcs, ch['STRG']['data'], ch['STRG']['count'],
                           ch['VECT']['data'], ch['VECT']['count'])
    return s


def _parse_arrays(c):
    if c['count'] == 0:
        return []
    d = c['data']
    offs = struct.unpack_from('>%dI' % c['count'], d, 0)
    out = []
    for o in offs:
        o -= 0x10
        size, it, flag, r9, idx, rc = struct.unpack_from('>iIBBHI', d, o)
        elems = [struct.unpack_from('>HHI', d, o + 16 + 8 * k) for k in range(size)]
        out.append(dict(flag=flag, r9=r9, iter=it, idx=idx, rc=rc, elems=elems))
    return out


def _decode_code(code, nwords, funcs, strg, nstr, vect, nvec):
    words = [struct.unpack_from('>BBH', code, i * 4) for i in range(nwords)]
    strs, p = {}, 0
    for _ in range(nstr):
        e = strg.index(b'\0', p)
        strs[p] = strg[p:e]
        p = e + 1
    starts, i = [], 0
    while i < nwords:
        starts.append(i)
        op, a, b = words[i]
        i += 2 if op == 2 and a in IMM_TYPES else 1
    startset = set(starts)
    fstart = {idx: nm for nm, idx in funcs}

    def dec(i):
        """(mnemonic, operands) when the instruction has a canonical text form, else None (-> .word)."""
        op, a, b = words[i]
        if op == 0 and a == 0 and b == 0:
            return 'nop', []
        if op == 1 and a in EXPR and b == 0:
            return 'expr', [EXPR[a]]
        if op == 2:
            if a in IMM_TYPES:
                if b:
                    return None
                v = struct.unpack_from('>I', code, (i + 1) * 4)[0]
                return {1: 'push.int', 2: 'push.float'}.get(a, 'push.imm'), ([v] if a in (1, 2) else [a, v])
            if a == 3:
                return ('push.str', [strs[b]]) if b in strs else None
            if a == 4:
                return ('push.vec', [struct.unpack_from('>III', vect, b * 12)]) if b < nvec else None
            if a == 0x2C:
                return 'push.people', [b]
            return 'push.type', [a, b]
        if op in (3, 4, 0x11):
            if a >> 4:
                return None
            sc = SCOPES.get(a, 'scope%d' % a)
            return {3: 'load', 4: 'store', 0x11: 'loadref'}[op], [sc, _signed16(b)]
        if op == 5:
            sc = SCOPES.get(a & 15, 'scope%d' % (a & 15))
            return 'storev', [a >> 4, sc, _signed16(b)]
        if op in (6, 13, 14):
            return ({6: 'pop', 13: 'reserve', 14: 'cleartop'}[op], [a]) if b == 0 else None
        if op == 7:
            t = (a << 16) + b
            return ('call', [t]) if t in startset else None
        if op == 8 and a == 0 and b == 0:
            return 'return', []
        if op == 9:
            return 'method', [a, b]
        if op in (10, 11, 12):
            t = (a << 16) + b
            return ({10: 'jnz', 11: 'jz', 12: 'jmp'}[op], [t]) if t in startset else None
        if op == 15 and a == 0 and b == 0:
            return 'end', []
        if op == 16 and a == 0:
            return 'line', [b]
        return None

    decoded, targets = {}, set()
    for i in starts:
        d = dec(i)
        decoded[i] = d
        if d and d[0] in ('jmp', 'jz', 'jnz'):
            targets.add(d[1][0])
        if d and d[0] == 'call' and d[1][0] not in fstart:
            targets.add(d[1][0])
    labels = {t: 'L%d' % (n + 1) for n, t in enumerate(sorted(targets))}
    items = []
    if starts and starts[0] == 0 and 0 not in fstart:
        raise FormatError('code before the first function')
    for i in starts:
        if i in fstart:
            items.append(('func', fstart[i]))
        if i in labels:
            items.append(('label', labels[i]))
        d = decoded[i]
        if d is None:
            n = 2 if words[i][0] == 2 and words[i][1] in IMM_TYPES else 1
            for k in range(n):
                items.append(('op', '.word', [struct.unpack_from('>I', code, (i + k) * 4)[0]]))
            continue
        m, args = d
        if m in ('jmp', 'jz', 'jnz'):
            args = [labels[args[0]]]
        elif m == 'call':
            args = [fstart.get(args[0]) or labels[args[0]]]
        items.append(('op', m, args))
    return items



def _pad16(b):
    return b + b'\0' * (-len(b) % 16)


def _chunk(tag, count, u14, cid, data):
    data = _pad16(data)
    return struct.pack('>4sIIIIIII', tag, 0x20 + len(data), 0, 0, count, u14, cid, 0) + data


def build_bin(s):
    funcs, labels, order = [], {}, []
    pc = 0
    for it in s.items:
        if it[0] == 'func':
            if any(f[0] == it[1] for f in funcs):
                raise FormatError('duplicate function ' + it[1])
            funcs.append((it[1], pc))
        elif it[0] == 'label':
            if it[1] in labels:
                raise FormatError('duplicate label ' + it[1])
            labels[it[1]] = pc
        else:
            order.append(it)
            pc += 2 if it[1] in ('push.int', 'push.float', 'push.imm') else 1
    nwords = pc
    if nwords and (not funcs or funcs[0][1] != 0):
        raise FormatError('code before the first function')
    fidx = dict(funcs)
    strs, strmap, vecs, vecmap = bytearray(), {}, [], {}
    code = bytearray()

    def target(x):
        if isinstance(x, tuple) and x[0] == '@':
            return x[1]
        if x in labels:
            return labels[x]
        if x in fidx:
            return fidx[x]
        raise FormatError('unknown label or function: %s' % x)

    def w(op, a, b):
        code.extend(struct.pack('>BBH', op, a & 0xFF, b & 0xFFFF))

    for it in order:
        m, a = it[1], it[2]
        if m == '.word':
            code.extend(struct.pack('>I', a[0]))
        elif m == 'nop': w(0, 0, 0)
        elif m == 'expr': w(1, EXPR_REV[a[0]], 0)
        elif m == 'push.int': w(2, 1, 0); code.extend(struct.pack('>I', a[0] & 0xFFFFFFFF))
        elif m == 'push.float': w(2, 2, 0); code.extend(struct.pack('>I', a[0]))
        elif m == 'push.imm': w(2, a[0], 0); code.extend(struct.pack('>I', a[1] & 0xFFFFFFFF))
        elif m == 'push.str':
            if a[0] not in strmap:
                strmap[a[0]] = len(strs)
                strs.extend(a[0] + b'\0')
            w(2, 3, strmap[a[0]])
        elif m == 'push.vec':
            if a[0] not in vecmap:
                vecmap[a[0]] = len(vecs)
                vecs.append(a[0])
            w(2, 4, vecmap[a[0]])
        elif m == 'push.people': w(2, 0x2C, a[0])
        elif m == 'push.type': w(2, a[0], a[1])
        elif m in ('load', 'store', 'loadref'):
            w({'load': 3, 'store': 4, 'loadref': 0x11}[m], scope_num(a[0]), a[1])
        elif m == 'storev': w(5, (a[0] << 4) | scope_num(a[1]), a[2])
        elif m == 'pop': w(6, a[0], 0)
        elif m == 'reserve': w(13, a[0], 0)
        elif m == 'cleartop': w(14, a[0], 0)
        elif m == 'call': t = target(a[0]); w(7, t >> 16, t)
        elif m == 'return': w(8, 0, 0)
        elif m == 'method': w(9, a[0], a[1])
        elif m in ('jnz', 'jz', 'jmp'):
            t = target(a[0]); w({'jnz': 10, 'jz': 11, 'jmp': 12}[m], t >> 16, t)
        elif m == 'end': w(15, 0, 0)
        elif m == 'line': w(16, 0, a[0])
        else:
            raise FormatError('unknown mnemonic ' + m)
    ft, names = bytearray(), bytearray()
    first = 0x20 + 8 * len(funcs)
    for nm, idx in funcs:
        ft.extend(struct.pack('>II', idx, first + len(names)))
        names.extend(nm.encode('latin1') + b'\0')
    ftbl = _chunk(b'FTBL', len(funcs), first, s.ftbl_id, bytes(ft + names))
    head = _chunk(b'HEAD', len(funcs), 0, 0, b''.join(struct.pack('>I', i) for _, i in funcs) + bytes(4))
    codec = _chunk(b'CODE', len(funcs), nwords, 0, bytes(code))
    gvar = _chunk(b'GVAR', len(s.gvars), 8, 0, b''.join(struct.pack('>HHI', *g) for g in s.gvars))
    strg = _chunk(b'STRG', len(strmap), 0, 0, bytes(strs))
    vect = _chunk(b'VECT', len(vecs), 12, 0, b''.join(struct.pack('>III', *v) for v in vecs))
    giri = _chunk(b'GIRI', len(s.people), 0, 0, b''.join(struct.pack('>II', *p) for p in s.people))
    arry = _chunk(b'ARRY', len(s.arrays), 0, 0, _build_arrays(s.arrays))
    body = ftbl + head + codec + gvar + strg + vect + giri + arry
    return struct.pack('>4sIII', b'TCOD', 16 + len(body), 0, 0) + body


def _build_arrays(arrays):
    if not arrays:
        return struct.pack('>I', 0x10) + b'\0' * 12
    off = 0x10 + 4 * len(arrays)
    table, body = b'', b''
    for a in arrays:
        table += struct.pack('>I', off + len(body))
        body += struct.pack('>iIBBHI', len(a['elems']), a['iter'], a['flag'], a['r9'], a['idx'], a['rc'])
        body += b''.join(struct.pack('>HHI', *e) for e in a['elems'])
    return table + body
