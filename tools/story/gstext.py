"""The game's message banks (GSmsg's MsgBank) read from the disc, and a bank grown by new texts. Read-only on the disc.

Bank: u16 group at 0, font at 3, u16 count at 4, language ('US') at 6, then from 0x10 one (key u32, offset u32) pair per
message sorted by key; a message number is group << 20 | key. Text: UTF-16 units (big endian), 0 ends it, 0xFFFF starts a
control code: one byte + that code's argument bytes. Shown as UTF-8 with {XX} / {XX aa bb} for control codes and {{ for
a {, the same form docs/MODDING.md uses for "text" blocks (games/xd/src/data/xd_data_mods.cpp is the reference)."""
import re
import struct

import tigafmt

FormatError = tigafmt.FormatError
TEXT_BASE = 900000

TEXT_LIMIT = 0x100000


def ctrl_args(c):
    if c in (7, 9, 56, 82, 83, 84, 91, 92):
        return 1
    return 4 if c == 8 else 0


def text_at(b, at):
    """(text, end) of the message starting at byte `at`."""
    out, p = [], at
    while p + 2 <= len(b):
        ch = struct.unpack_from('>H', b, p)[0]
        p += 2
        if ch == 0:
            return ''.join(out), p
        if ch == 0xFFFF:
            n = 1 + ctrl_args(b[p])
            out.append('{' + ' '.join('%02X' % x for x in b[p:p + n]) + '}')
            p += n
        elif ch == 0x7B:
            out.append('{{')
        else:
            out.append(chr(ch))
    raise FormatError('message text runs past the end of its bank')


def parse_bank(b):
    """{key: text} of a bank's messages."""
    count = struct.unpack_from('>H', b, 4)[0]
    res = {}
    for i in range(count):
        key, off = struct.unpack_from('>II', b, 0x10 + 8 * i)
        res[key] = text_at(b, off)[0]
    return res


def encode(text):
    out = bytearray()
    i = 0
    while i < len(text):
        c = text[i]
        if c == '{':
            if text[i + 1:i + 2] == '{':
                out += b'\x00{'
                i += 2
                continue
            j = text.find('}', i)
            if j < 0:
                raise ValueError('"{" without "}" (a control code is {XX}; write {{ for a brace)')
            try:
                bs = bytes(int(x, 16) for x in text[i + 1:j].split())
            except ValueError:
                raise ValueError('bad control code %s' % text[i:j + 1])
            if not bs or len(bs) != 1 + ctrl_args(bs[0]):
                raise ValueError('control code %s has the wrong number of bytes' % text[i:j + 1])
            out += b'\xff\xff' + bs
            i = j + 1
            continue
        o = ord(c)
        if o > 0xFFFE or o == 0:
            raise ValueError('character %r can not be written in the game\'s text' % c)
        out += struct.pack('>H', o)
        i += 1
    out += b'\x00\x00'
    return bytes(out)


def add_texts(orig, new):
    """The bank `orig` with `new` = [(key, text)] added (keys above every key of the bank, ascending)."""
    count = struct.unpack_from('>H', orig, 4)[0]
    last = struct.unpack_from('>I', orig, 0x10 + 8 * (count - 1))[0] if count else -1
    keys = [k for k, _ in new]
    if keys != sorted(set(keys)) or (keys and keys[0] <= last):
        raise ValueError('new text numbers must be ascending and above the bank\'s last (%d)' % last)
    shift = 8 * len(new)
    head = bytearray(orig[:0x10])
    struct.pack_into('>H', head, 4, count + len(new))
    table = bytearray()
    for i in range(count):
        k, off = struct.unpack_from('>II', orig, 0x10 + 8 * i)
        table += struct.pack('>II', k, off + shift)
    body = bytearray(orig[0x10 + 8 * count:])
    if (len(body) + 0x10 + len(table) + shift) % 2:
        body += b'\x00'
    at = 0x10 + len(table) + shift + len(body)
    newtab, texts = bytearray(), bytearray()
    for k, t in new:
        newtab += struct.pack('>II', k, at + len(texts))
        texts += encode(t)
    return bytes(head + table + newtab + body + texts)



def common_bank(d):
    """{key: text} of the game's common message table (the US one in main.dol), {} if it is not found."""
    hdr = d.read(0, 0x440)
    dolo = struct.unpack_from('>I', hdr, 0x420)[0]
    h = d.read(dolo, 0x100)
    size = max(struct.unpack_from('>I', h, 4 * i)[0] + struct.unpack_from('>I', h, 0x90 + 4 * i)[0] for i in range(18))
    dol = d.read(dolo, size)
    for m in re.finditer(rb'\x00\x00.(.)(..)US', dol, re.S):
        o = m.start()
        c = struct.unpack_from('>H', dol, o + 4)[0]
        if c < 500 or o + 0x10 + 8 * c > len(dol):
            continue
        ks = struct.unpack_from('>%dI' % c, b''.join(dol[o + 0x10 + 8 * i:o + 0x14 + 8 * i] for i in range(c)))
        if list(ks) == sorted(set(ks)):
            return parse_bank(dol[o:o + 0x20000])
    return {}
