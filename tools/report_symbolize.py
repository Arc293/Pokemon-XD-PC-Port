#!/usr/bin/env python3
"""Puts function names (and source lines) into a bug report's tasks.txt.

A player's release build ships without symbols, so tasks.txt (the F10 / crash / stuck report's "what the game is
waiting for") lists each call as <program>+0x<offset>, for example  xd.exe+0x1a2b3c.  This tool looks the offsets up
with the SAME build's symbols and writes tasks_symbolized.txt next to the file.

    python tools/report_symbolize.py <report folder | report .zip | tasks.txt> [--symbols <folder>] [--out <file>]

--symbols  a folder holding that build's program file and symbols: xd.exe + xd.pdb (Windows; build\\symbols\\<version>\\),
           or the unstripped xd binary (Linux / Mac). Default: every build\\symbols\\*\\ folder (and build\\symbols itself)
           is tried and the one whose link time stamp and size equal the report's "program image:" line is used
           (Windows). The report's info.txt says which port commit it was.
Windows reads the PDB with dbghelp.dll (Windows' own copy is enough). Linux / Mac use llvm-symbolizer or addr2line.
Report files never contain the player's paths (report_scrub.cpp), and this tool adds only function names and the
build's own source file names.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

TOKEN = re.compile(r"\b([A-Za-z0-9_.\-]+)\+0x([0-9a-fA-F]+)\b")
IMAGE = re.compile(r"program image: base 0x([0-9a-fA-F]+), link time stamp 0x([0-9a-fA-F]+), size 0x([0-9a-fA-F]+)")


def pe_stamp_size(path):
    """(link time stamp, SizeOfImage) of a PE file, or None."""
    try:
        with open(path, "rb") as f:
            head = f.read(4096)
        off = int.from_bytes(head[0x3C:0x40], "little")
        if head[off:off + 4] != b"PE\0\0":
            return None
        stamp = int.from_bytes(head[off + 8:off + 12], "little")
        opt = off + 24
        size = int.from_bytes(head[opt + 56:opt + 60], "little")
        return stamp, size
    except OSError:
        return None


def find_symbols(root, image):
    """The folder under build\\symbols whose xd.exe matches the report's image line."""
    here = os.path.dirname(os.path.abspath(__file__))
    top = os.path.join(os.path.dirname(here), "build", "symbols")
    candidates = [top] + [os.path.join(top, d) for d in sorted(os.listdir(top))] if os.path.isdir(top) else []
    for folder in candidates:
        exe = os.path.join(folder, "xd.exe")
        if os.path.isfile(exe) and image is not None and pe_stamp_size(exe) == image:
            return folder
    return None


class Dbghelp:
    def __init__(self, exe):
        import ctypes
        from ctypes import wintypes as W
        self.ct, self.W = ctypes, W
        self.d = ctypes.WinDLL("dbghelp.dll")

        class SI(ctypes.Structure):
            _fields_ = [("SizeOfStruct", W.ULONG), ("TypeIndex", W.ULONG), ("Reserved", ctypes.c_uint64 * 2),
                        ("Index", W.ULONG), ("Size", W.ULONG), ("ModBase", ctypes.c_uint64), ("Flags", W.ULONG),
                        ("Value", ctypes.c_uint64), ("Address", ctypes.c_uint64), ("Register", W.ULONG),
                        ("Scope", W.ULONG), ("Tag", W.ULONG), ("NameLen", W.ULONG), ("MaxNameLen", W.ULONG),
                        ("Name", ctypes.c_char * 512)]

        class LN(ctypes.Structure):
            _fields_ = [("SizeOfStruct", W.DWORD), ("Key", ctypes.c_void_p), ("LineNumber", W.DWORD),
                        ("FileName", ctypes.c_char_p), ("Address", ctypes.c_uint64)]

        self.SI, self.LN = SI, LN
        d = self.d
        d.SymFromAddr.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64), ctypes.POINTER(SI)]
        d.SymGetLineFromAddr64.argtypes = [W.HANDLE, ctypes.c_uint64, ctypes.POINTER(W.DWORD), ctypes.POINTER(LN)]
        d.SymLoadModuleEx.argtypes = [W.HANDLE, W.HANDLE, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint64, W.DWORD,
                                      ctypes.c_void_p, W.DWORD]
        d.SymLoadModuleEx.restype = ctypes.c_uint64
        self.h = W.HANDLE(0x5151)
        d.SymSetOptions(0x2 | 0x10 | 0x4)
        d.SymInitialize(self.h, os.path.dirname(exe).encode(), False)
        self.base = 0x10000000
        size = os.path.getsize(exe)
        got = d.SymLoadModuleEx(self.h, None, exe.encode(), None, self.base, size, None, 0)
        if not got:
            raise RuntimeError("dbghelp could not load " + exe)

    def lookup(self, rva):
        ct = self.ct
        s = self.SI()
        s.SizeOfStruct = 88
        s.MaxNameLen = 512
        disp = ct.c_uint64()
        if not self.d.SymFromAddr(self.h, self.base + rva, ct.byref(disp), ct.byref(s)):
            return ""
        out = s.Name.decode(errors="replace")
        ln = self.LN()
        ln.SizeOfStruct = ct.sizeof(self.LN)
        dd = self.W.DWORD()
        if self.d.SymGetLineFromAddr64(self.h, self.base + rva, ct.byref(dd), ct.byref(ln)) and ln.FileName:
            out += " (%s:%d)" % (os.path.basename(ln.FileName.decode(errors="replace")), ln.LineNumber)
        return out


class Posix:
    def __init__(self, binary):
        self.binary = binary
        self.tool = shutil.which("llvm-symbolizer") or shutil.which("addr2line")
        if not self.tool:
            raise RuntimeError("needs llvm-symbolizer or addr2line")

    def lookup(self, rva):
        if "addr2line" in os.path.basename(self.tool):
            cmd = [self.tool, "-f", "-C", "-e", self.binary, hex(rva)]
        else:
            cmd = [self.tool, "--obj=" + self.binary, "--demangle", "--functions", hex(rva)]
        out = subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()
        if not out or out[0].startswith("??"):
            return ""
        name = out[0]
        where = os.path.basename(out[1].split(":")[0]) + ":" + out[1].split(":")[1] if len(out) > 1 and ":" in out[1] and not out[1].startswith("??") else ""
        return name + (" (%s)" % where if where else "")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", help="report folder, report .zip or tasks.txt")
    ap.add_argument("--symbols", help="folder with that build's xd.exe + xd.pdb (or the unstripped binary)")
    ap.add_argument("--out", help="output file (default: tasks_symbolized.txt next to the input)")
    args = ap.parse_args()

    tmp = None
    src = args.report
    if os.path.isdir(src):
        src = os.path.join(src, "tasks.txt")
    elif src.lower().endswith(".zip"):
        tmp = tempfile.mkdtemp(prefix="symbolize_")
        with zipfile.ZipFile(src) as z:
            names = [n for n in z.namelist() if n.lower().endswith("tasks.txt")]
            if not names:
                sys.exit("no tasks.txt in " + src)
            z.extract(names[0], tmp)
            src = os.path.join(tmp, names[0])
    if not os.path.isfile(src):
        sys.exit("no tasks.txt at " + src)
    text = open(src, encoding="utf-8", errors="replace").read()

    m = IMAGE.search(text)
    image = (int(m.group(2), 16), int(m.group(3), 16)) if m else None
    folder = args.symbols or find_symbols(None, image)
    if not folder:
        sys.exit("no matching symbols found: pass --symbols <build\\symbols\\<version>> (xd.exe + xd.pdb of that build)")
    exe = os.path.join(folder, "xd.exe")
    if not os.path.isfile(exe):
        exe = os.path.join(folder, "xd")
    if not os.path.isfile(exe):
        sys.exit("no xd.exe / xd in " + folder)
    if image is not None and exe.endswith(".exe") and pe_stamp_size(exe) != image:
        print("WARNING: this xd.exe is not the build of the report (time stamp / size differ): names may be wrong", file=sys.stderr)
    sym = Dbghelp(exe) if os.name == "nt" and exe.endswith(".exe") else Posix(exe)

    program = os.path.basename(exe)
    cache = {}
    lines = []
    for line in text.splitlines():
        extra = []
        for mm in TOKEN.finditer(line):
            module = mm.group(1).lower()
            if module != program.lower() and not module.endswith(".exe"):
                continue
            rva = int(mm.group(2), 16)
            if rva not in cache:
                cache[rva] = sym.lookup(rva)
            if cache[rva] and cache[rva] not in line:
                extra.append(cache[rva])
        lines.append(line + ("   <- " + " | ".join(extra) if extra else ""))
    out = args.out or os.path.join(os.path.dirname(src) if tmp is None else os.getcwd(), "tasks_symbolized.txt")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote %s (%d different addresses looked up in %s)" % (out, len(cache), exe))
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
