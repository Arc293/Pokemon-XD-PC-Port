"""Example story mod with its own story flag: the healing machine in the lab's first floor (D1_labo_1F) remembers that you talked
to it. The first time it says one line and switches the flag `machine_seen` on; every time after that (also after you saved and
continued) it says another line. The flag is the mod's own: it is saved in the normal save, and the game gives it its number.

  python -I tools/story/xdscript.py extract <disc> <scratch>/bins
  python -I tools/story/xdscript.py decompile <scratch>/bins/D1_labo_1F.bin <scratch>/D1_labo_1F.xds --disc <disc>
  python -I tools/story/examples/machine_memory.py <scratch>/D1_labo_1F.xds <scratch>/D1_labo_1F.edited.xds
  python -I tools/story/xdscript.py mod <scratch>/D1_labo_1F.edited.xds --out <mods folder>/story-machine-memory \
          --name story-machine-memory --disc <disc>

The edits are made on YOUR decompiled copy (game data stays out of the repo). All the words are this example's own."""
import sys

NEW_TEXTS = '''
; --- added by the example: two new message texts and a story flag of the mod's own ---
text @first_time "{07 00}Hello! First time we talk.{00}I will remember you.{02}"
text @again "{07 00}Welcome back! I remembered you,{00}even after saving the game.{02}"
'''

NEW_FUNC = '''
func memory_line
    reserve 0
    flag @machine_seen              ; the flag's number (the game fills it in when mods load)
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr eq                         ; 1 = the flag is still off: the first visit
    jz mm_again
    push.int 0
    push.int 1
    push.int @first_time
    loadref preset[40]
    method Menu.winMsgOpenField
    pop 4
    push.int 1
    loadref preset[40]
    method Menu.winMsgCloseField
    pop 2
    flag @machine_seen
    method G.flagOn                 ; remember it: this goes into the save
    pop 1
    jmp mm_end
  mm_again:
    push.int 0
    push.int 1
    push.int @again
    loadref preset[40]
    method Menu.winMsgOpenField
    pop 4
    push.int 1
    loadref preset[40]
    method Menu.winMsgCloseField
    pop 2
  mm_end:
    cleartop 0
    return
'''


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit('the decompiled script does not hold %r exactly once (%d times): is this D1_labo_1F?' % (old, text.count(old)))
    return text.replace(old, new)


def main():
    src, dst = sys.argv[1:3]
    t = open(src, encoding='utf-8').read()
    t = once(t, 'func tako_machine\n    reserve 2\n', 'func tako_machine\n    reserve 2\n    call memory_line\n')
    t = once(t, '\nfunc preprocess', NEW_TEXTS + '\nfunc preprocess')
    t = t.rstrip('\n') + '\n' + NEW_FUNC
    open(dst, 'w', encoding='utf-8', newline='\n').write(t)
    print('wrote', dst)


main()
