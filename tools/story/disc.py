"""Read-only access to a GameCube disc image: FST listing, FSYS archive members, LZSS unpacking.
Mirrors engine/formats/lzss_fsys.c. Used by xdscript.py; reads the disc only."""
import struct

be32 = lambda b, o=0: struct.unpack_from('>I', b, o)[0]


def lzss_unpack(data):
    if len(data) < 16 or data[:4] != b'LZSS':
        raise ValueError('not LZSS')
    total = be32(data, 4)
    out = bytearray()
    window = bytearray(0x1000)
    wpos, flags, i, n = 0xFEE, 0, 16, len(data)
    while len(out) < total:
        flags >>= 1
        if not flags & 0x100:
            if i >= n:
                break
            flags = data[i] | 0xFF00
            i += 1
        if flags & 1:
            if i >= n:
                break
            b = data[i]; i += 1
            out.append(b); window[wpos] = b; wpos = (wpos + 1) & 0xFFF
        else:
            if i + 1 >= n:
                break
            lo, hi = data[i], data[i + 1]; i += 2
            off = lo | ((hi & 0xF0) << 4)
            for k in range((hi & 0xF) + 3):
                if len(out) >= total:
                    break
                c = window[(off + k) & 0xFFF]
                out.append(c); window[wpos] = c; wpos = (wpos + 1) & 0xFFF
    if len(out) != total:
        raise ValueError('short LZSS stream')
    return bytes(out)


class Disc:
    def __init__(self, path):
        self.f = open(path, 'rb')
        hdr = self.read(0, 0x440)
        fo, fs = be32(hdr, 0x424), be32(hdr, 0x428)
        fst = self.read(fo, fs)
        count = be32(fst, 8)
        names = fst[count * 12:]
        self.files = {}
        i, stack = 1, [(count, '')]
        while i < count:
            while stack and i >= stack[-1][0]:
                stack.pop()
            prefix = stack[-1][1] if stack else ''
            w0, a, b = struct.unpack_from('>III', fst, i * 12)
            nm = names[w0 & 0xFFFFFF:].split(b'\0', 1)[0].decode('latin1')
            if w0 >> 24:
                stack.append((b, prefix + nm + '/'))
            else:
                self.files[prefix + nm] = (a, b)
            i += 1

    def read(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def file(self, path):
        o, s = self.files[path]
        return self.read(o, s)


def fsys_entries(data):
    """Yield (index, name, type, getter) per FSYS member; getter() returns the unpacked bytes (lazy: LZSS is slow)."""
    n = be32(data, 0x0C)
    info = be32(data, 0x18)
    table = be32(data, info)
    for k in range(n):
        h = be32(data, table + 4 * k)
        off, usize, fl, psize, typ, no = (be32(data, h + 4), be32(data, h + 8), be32(data, h + 0x0C),
                                           be32(data, h + 0x14), be32(data, h + 0x20), be32(data, h + 0x24))
        name = data[no:data.index(b'\0', no)].decode('latin1')
        if fl & 0x80000000:
            get = (lambda o=off, p=psize: lzss_unpack(data[o:o + p]))
        else:
            get = (lambda o=off, u=usize: data[o:o + u])
        yield k, name, typ, get
