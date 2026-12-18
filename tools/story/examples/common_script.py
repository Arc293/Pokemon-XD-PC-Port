"""Example story mod: a changed COMMON (shared) script.

Every room's script can call functions of one shared script (doors, fades, shops, the TVs). This example changes three of its functions so that
each one also tells a Lua function that it ran (the Lua side only logs; the tests read the log):
  preprocess  -> lua "common_probe" 1   (the game runs it when a room's scripts start)
  postprocess -> lua "common_probe" 2
  fade_in     -> lua "common_probe" 3   (rooms call it to fade the picture in)

  python -I tools/story/xdscript.py extract <disc> <scratch>/bins
  python -I tools/story/xdscript.py decompile <scratch>/bins/common_script.bin <scratch>/common.xds
  python -I tools/story/examples/common_script.py <scratch>/common.xds <scratch>/common_changed.xds
  python -I tools/story/xdscript.py mod <scratch>/common_changed.xds --out <mods folder>/story-common-script --name story-common-script --disc <disc> \
          --lua tools/story/examples/common_script

The edit is made on YOUR decompiled copy (game data stays out of the repo). Everything the example adds is its own."""
import re
import sys


def add_probe(text, func, number, after='reserve'):
    m = re.search(r'^func %s\n(.*?)(?=^func |\Z)' % func, text, re.S | re.M)
    if not m:
        sys.exit('no function %s in the script' % func)
    body = m.group(0)
    lines = body.split('\n')

    out, done = [], False
    for ln in lines:
        out.append(ln)
        if not done and ln.strip().startswith('reserve '):
            out.append('    lua "common_probe" %d 0 0' % number)
            done = True
    if not done:
        out.insert(1, '    lua "common_probe" %d 0 0' % number)
    return text.replace(body, '\n'.join(out), 1)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    text = open(src, encoding='utf-8').read()
    for func, n in (('preprocess', 1), ('postprocess', 2), ('fade_in', 3)):
        text = add_probe(text, func, n)
    open(dst, 'w', encoding='utf-8', newline='\n').write(text)
    print('wrote', dst)


main()
