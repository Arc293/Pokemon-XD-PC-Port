#!/usr/bin/env python3
"""XD_ADDR_WINDOW=ON (docs/MAC_ARM.md): copies of the decomp's game files with the hand-written address casts that cannot
work when a pointer is not below 4 GB spelled so they do. Two rewrites, both mechanical, both the same program text
as far as a below-4-GB program is concerned:

  1. "number to pointer":  (T*)(u32 expression)  ->  PC_PTR(T*, expression)   (the spelling the decomp's own 2026-11-10
     sweep uses for the other ~190 of its 244; PC_PTR goes through the window: tools/window_headers.py)
  2. "pointer to number that is then used as a wide number":  (u32)pointer  ->  (GCuptr)pointer  where the cut value is
     compared with, assigned to, or passed as a pointer-sized integer or pointer (e.g. gsfsys: `(u32)res->dvdFile == handle`
     where handle is a GCuptr: equal only while pointers are below 4 GB).

    python tools/window_rewrite.py <snapshot> <flags.json> <out dir> <list file> [<stripped dir>]

Reads every game file with libclang (the same arguments the build's table generator uses). Literal numbers are left alone
(NULL, fixed GameCube addresses reach the stand-in's low view of the game's memory, numbers kept in a pointer such as
`(void*)0x3ACF` pass through the window unchanged). The changed files are written to <out dir>/<path under src/>; a file the
table generator made its own copy of (<stripped dir>) is rewritten there in place. <list file> gets one line per file
written to <out dir>: its path under src/ (CMake compiles the copy in the snapshot file's place). The snapshot is never
touched. These are the sites of DECOMP_ASKS.md sections 2a and 3: the day the decomp has them spelled with the helpers
there is nothing left to write.

"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

NL = chr(10)
CRLF = chr(13) + chr(10)

ALWAYS = {}
HEAD = "#include <dolphin/types.h>" + NL + "#include <game/gcptr.h>" + NL




TEXT_PATCHES = {





    "game/pxdvs/app/hero/hero.cpp": [
        (("void heroCreate(Hero* hero, u32 name, u8 sex) {", "void heroCreate(Hero* hero, PCARG(u32, GCuptr) name, u8 sex) {"),
         "void heroCreate(Hero* hero, GCuptr name, u8 sex) {"),
    ],

}



DEBUG_RES = os.environ.get("XD_WINDOW_DEBUG_RES") == "1"
if DEBUG_RES:
    TEXT_PATCHES["game/pxdvs/GSAPI/GSres/GSres.cpp"] = []
    TEXT_PATCHES["game/pxdvs/GSAPI/GSmemman/GSmemman.cpp"] = [
        ("void* GSmemAllocHeap(s32 heap, u32 size) {\n    void* p = OSAllocFromHeap(heap, size);\n    return p;",
         "#include \"port_addr_window.h\"\n"
         "void* GSmemAllocHeap(s32 heap, u32 size) {\n    void* p = OSAllocFromHeap(heap, size);\n"
         "    if ((unsigned long long)(unsigned long)p >= 0x80000000ull && (unsigned long long)(unsigned long)p < 0x100000000ull) "
         "PortWin_Note(\"RESDEBUG GSmemAllocHeap returned a raw GameCube address (value shown = heap<<32 | size)\", ((unsigned long long)heap << 32) | size);\n    return p;"),
    ]
DEBUG_RES_MACRO = ('#include "port_addr_window.h"\n'
                   '#define PORT_RES_CHECK(m, g, i) do { unsigned long long v_ = (unsigned long long)(unsigned long)(m); '
                   'if (v_ >= 0x80000000ull && v_ < 0x100000000ull) PortWin_Note("RESDEBUG resource memory is a raw GameCube address (value shown = group<<32 | id)", '
                   '((unsigned long long)(g) << 32) | (i)); } while (0)\n')



def one(args):
    rel, lang, extra, snap, flags, stripped = args
    sys.setrecursionlimit(30000)
    skip = os.environ.get("XD_WINDOW_REWRITE_SKIP")
    if skip and __import__("re").search(skip, rel):
        return (rel, 0, 0, 0, 0, None, False, [])
    import gen_disc_tables as gdt
    ci = gdt.cindex()
    K, TK = ci.CursorKind, ci.TypeKind
    path = Path(snap) / "src" / rel
    inplace = False
    if stripped and (Path(stripped) / rel).exists():


        extra = list(extra) + [str(path.parent)]
        path = Path(stripped) / rel
        inplace = True
    tu = ci.Index.create().parse(str(path), args=gdt.clang_args(flags, lang, flags.get("pc_target", gdt.PC_TARGET), extra) + ["-Wshorten-64-to-32", "-Werror=int-conversion"])
    data = path.read_bytes()
    main = os.path.normcase(os.path.abspath(str(path)))
    ints = (TK.INT, TK.UINT, TK.LONG, TK.ULONG, TK.SHORT, TK.USHORT, TK.ENUM, TK.CHAR_S, TK.UCHAR, TK.SCHAR)
    wide_ints = (TK.LONGLONG, TK.ULONGLONG, TK.POINTER, TK.LONG, TK.ULONG)

    def is_wide(t):
        t = t.get_canonical()
        return t.kind in wide_ints and t.get_size() == 8

    def strip(e):
        while e is not None and e.kind in (K.UNEXPOSED_EXPR, K.PAREN_EXPR):
            ch = list(e.get_children())
            if not ch:
                break
            e = ch[0]
        return e

    def walk(c, stack):
        yield c, stack
        stack.append(c)
        for ch in c.get_children():
            yield from walk(ch, stack)
        stack.pop()

    def wide_context(c, stack):
        """Is the value of the expression c used as a pointer-sized integer / pointer (an implicit widening)?"""
        i = len(stack) - 1
        child = c
        while i >= 0 and stack[i].kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
            child = stack[i]
            i -= 1
        if i < 0:
            return False
        p = stack[i]
        cs, ce = child.extent.start.offset, child.extent.end.offset
        if p.kind in (K.BINARY_OPERATOR, K.COMPOUND_ASSIGNMENT_OPERATOR):
            kids = list(p.get_children())
            others = [k for k in kids if not (k.extent.start.offset == cs and k.extent.end.offset == ce)]
            return len(others) == 1 and is_wide(others[0].type)
        if p.kind == K.VAR_DECL:
            return is_wide(p.type)
        if p.kind == K.CALL_EXPR:
            try:
                ptypes = list(p.referenced.type.argument_types())
            except Exception:
                return False
            args = [a for a in p.get_arguments()]
            for idx, a in enumerate(args):
                if a.extent.start.offset <= cs and ce <= a.extent.end.offset and idx < len(ptypes):
                    return is_wide(ptypes[idx])
        return False

    def unused_param(c, stack):
        """Is the cast c the argument for a parameter the decomp named unused* (never read): nothing to convert there."""
        i = len(stack) - 1
        child = c
        while i >= 0 and stack[i].kind in (K.PAREN_EXPR, K.UNEXPOSED_EXPR):
            child = stack[i]
            i -= 1
        if i < 0 or stack[i].kind != K.CALL_EXPR or stack[i].referenced is None:
            return False
        cs, ce = child.extent.start.offset, child.extent.end.offset
        names = [a.spelling for a in stack[i].referenced.get_arguments()]
        for idx, a in enumerate(stack[i].get_arguments()):
            if a.extent.start.offset <= cs and ce <= a.extent.end.offset and idx < len(names):
                return names[idx].startswith("unused")
        return False

    edits = []
    skipped = 0
    for c, stack in walk(tu.cursor, []):
        if c.kind != K.CSTYLE_CAST_EXPR or c.location.file is None:
            continue
        if os.path.normcase(os.path.abspath(c.location.file.name)) != main:
            continue
        ch = list(c.get_children())
        if not ch:
            continue
        sub = ch[-1]
        inner = strip(sub)
        try:
            dst = c.type.get_canonical()
            srct = (inner if inner is not None else sub).type.get_canonical()
        except Exception:
            continue
        a_dir = dst.kind == TK.POINTER and srct.kind in ints and srct.get_size() <= 4
        b_dir = dst.kind in ints and dst.get_size() <= 4 and srct.kind == TK.POINTER
        if not (a_dir or b_dir):
            continue
        if a_dir and inner is not None and inner.kind == K.INTEGER_LITERAL:
            continue
        if a_dir and unused_param(c, stack):
            continue
        if b_dir and not wide_context(c, stack):
            continue
        toks = list(c.get_tokens())
        if not toks or toks[0].spelling != "(":
            skipped += 1
            continue

        depth, close = 0, None
        for i, t in enumerate(toks):
            if t.spelling == "(":
                depth += 1
            elif t.spelling == ")":
                depth -= 1
                if depth == 0:
                    close = i
                    break
        if close is None or close + 1 >= len(toks):
            skipped += 1
            continue
        start = toks[0].extent.start.offset
        end = sub.extent.end.offset
        tstart = toks[0].extent.end.offset
        tend = toks[close].extent.start.offset
        sstart = sub.extent.start.offset
        if not (tstart <= tend < sstart <= end):
            skipped += 1
            continue
        ctype = data[tstart:tend].decode("utf-8", "replace").strip()
        if a_dir:
            expr = data[sstart:end].decode("utf-8", "replace")
            edits.append((start, end, "PC_PTR(%s, %s)" % (ctype, expr), "A"))
        else:
            edits.append((tstart, tend, "GCuptr", "B"))

    edits.sort(key=lambda e: (e[0], -e[1]))
    kept = []
    for e in edits:
        if kept and e[0] < kept[-1][1]:
            skipped += 1
            continue
        kept.append(e)
    prefix = ALWAYS.get(rel, "")
    if prefix and prefix.strip().encode() in data[:400]:
        prefix = ""
    if not kept and not prefix and rel not in TEXT_PATCHES:
        return (rel, 0, 0, 0, skipped, None, inplace, [])

    def apply(chosen):
        out = bytearray(data)
        for start, end, text, kind in sorted(chosen, reverse=True):
            out[start:end] = text.encode("utf-8")
        return bytes(out)

    def n_errors(body_bytes):
        t2 = ci.Index.create().parse(str(path), args=gdt.clang_args(flags, lang, flags.get("pc_target", gdt.PC_TARGET), extra) + ["-Werror=int-conversion"],
                                      unsaved_files=[(str(path), body_bytes.decode("utf-8", "replace"))])
        return sum(1 for d in t2.diagnostics if d.severity >= ci.Diagnostic.Error)


    def with_head(b):
        if HEAD.splitlines()[1].encode() in data[:400]:
            return b
        nl0 = CRLF if CRLF.encode() in data[:4096] else NL
        return HEAD.replace(NL, nl0).encode("utf-8") + b

    base_errors = sum(1 for d in tu.diagnostics if d.severity >= ci.Diagnostic.Error)
    if kept and n_errors(with_head(apply(kept))) > base_errors:
        fallback = [e for e in kept if e[3] != "D"]
        if fallback and n_errors(with_head(apply(fallback))) <= base_errors:
            skipped += len(kept) - len(fallback)
            kept = fallback
        else:
            skipped += len(kept)
            kept = []
    if not kept and not prefix and rel not in TEXT_PATCHES:
        return (rel, 0, 0, 0, skipped, None, inplace, [])
    body = apply(kept)
    for olds, new in TEXT_PATCHES.get(rel, []):
        fnl = CRLF if CRLF.encode() in body[:4096] else NL
        olds = (olds,) if isinstance(olds, str) else olds
        n = new.replace(NL, fnl).encode("utf-8")
        for old in olds:
            o = old.replace(NL, fnl).encode("utf-8")
            if o in body:
                body = body.replace(o, n)
                break
        else:
            if n not in body:
                raise SystemExit("window_rewrite: %s: neither %r nor its replacement is there: the decomp changed this file; "
                                 "see DECOMP_ASKS.md 3b" % (rel, olds[0]))
    if DEBUG_RES and rel.endswith("GSres/GSres.cpp"):
        import re as _re
        s = body.decode("utf-8", "replace")
        s = _re.sub(r"(\n[ ]*e->mem = [^;]+;)", lambda m: m.group(1) + " PORT_RES_CHECK(e->mem, grp, id);", s)
        s = s.replace("#pragma pool_strings off", "#pragma pool_strings off" + chr(10) + DEBUG_RES_MACRO, 1)
        body = s.encode("utf-8")
    head = ""
    if (kept or rel in TEXT_PATCHES) and HEAD.splitlines()[1].encode() not in data[:400]:
        head = HEAD
    nl = CRLF if CRLF.encode() in data[:4096] else NL
    body = ((head + prefix).replace(NL, nl)).encode("utf-8") + body
    n_a = sum(1 for e in kept if e[3] == "A")
    n_b = sum(1 for e in kept if e[3] == "B")
    n_d = sum(1 for e in kept if e[3] == "D")
    n_d += sum(1 for e in kept if e[3] == "W")

    report = [(rel, data[:e[0]].count(NL.encode()) + 1, e[2]) for e in kept
              if e[3] == "D" and e[2].startswith("void*") and not e[2].startswith("void*(")]

    for e in kept:
        if e[3] in ("A", "B"):
            ls = data.rfind(NL.encode(), 0, e[0]) + 1
            le = data.find(NL.encode(), e[0])
            report.append((rel, data[:e[0]].count(NL.encode()) + 1, e[3] + chr(9) + data[ls:le if le >= 0 else len(data)].decode("utf-8", "replace").strip().replace(chr(13), "")))
    if inplace:
        path.write_bytes(body)
        return (rel, n_a, n_b, n_d, skipped, None, True, report)
    return (rel, n_a, n_b, n_d, skipped, body, False, report)


def main_(argv):
    import json
    import gen_disc_tables as gdt
    snap, flags_file, out, listfile = Path(argv[1]), argv[2], Path(argv[3]), Path(argv[4])
    stripped = argv[5] if len(argv) > 5 else ""
    flags = json.loads(Path(flags_file).read_text(encoding="utf-8"))
    files = list(gdt.game_files(snap))
    jobs = min(8, os.cpu_count() or 4)
    work = [(s, l, e, str(snap), flags, stripped) for s, l, e in files]
    written, total_a, total_b, total_d, skipped, inplace_n = [], 0, 0, 0, 0, 0
    report = []
    with ProcessPoolExecutor(jobs) as ex:
        for rel, n_a, n_b, n_d, sk, body, inplace, rep_lines in ex.map(one, work, chunksize=4):
            report.extend(rep_lines)
            skipped += sk
            total_a += n_a
            total_b += n_b
            total_d += n_d
            if inplace:
                inplace_n += 1 if (n_a or n_b or n_d) else 0
                continue
            if body is None:
                continue
            p = out / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            old = p.read_bytes() if p.exists() else None
            if old != body:
                p.write_bytes(body)
            written.append(rel)
    listfile.write_text(NL.join(sorted(written)) + NL, encoding="utf-8", newline="")
    Path(str(listfile) + ".sites.tsv").write_text(
        "file" + chr(9) + "line" + chr(9) + "kind (A number->pointer, B pointer->number)" + chr(9) + "the line" + NL
        + NL.join(chr(9).join(str(x) for x in r) for r in sorted(report)) + NL, encoding="utf-8", newline="")
    print("window_rewrite: %d number-to-pointer casts, %d widened pointer-to-number casts, %d declaration / call pairs "
          "(a pointer parameter declared as a number), in %d copied files and %d of the build's stripped copies "
          "(%d not rewritable: in macros, nested, or the copy read worse) -> %s"
          % (total_a, total_b, total_d, len(written), inplace_n, skipped, out))


if __name__ == "__main__":
    main_(sys.argv)
