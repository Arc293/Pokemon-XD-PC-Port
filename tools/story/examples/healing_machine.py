"""Example story mod: the healing machine in the lab's first floor (D1_labo_1F) says new words and shows a new line first.

  python -I tools/story/xdscript.py extract <disc> <scratch>/bins
  python -I tools/story/xdscript.py decompile <scratch>/bins/D1_labo_1F.bin <scratch>/D1_labo_1F.xds --disc <disc>
  python -I tools/story/examples/healing_machine.py <scratch>/D1_labo_1F.xds <scratch>/D1_labo_1F.edited.xds
  python -I tools/story/xdscript.py mod <scratch>/D1_labo_1F.edited.xds --out <mods folder>/story-healing-machine \
          --name story-healing-machine --disc <disc>

The edits are made on YOUR decompiled copy (game data stays out of the repo); each is the same change docs/STORY_MODS.md
shows by hand. All the words are this example's own."""
import sys

NEW_TEXTS = '''
; --- added by the example: two new message texts (numbers are given by the compiler) ---
text @machine_greeting "{07 00}Story mod says hello!{00}Want to use the HEALING MACHINE?"
text @bonus_line "{07 00}This line is new: a function the{00}mod added to the room's script.{02}"
'''

NEW_FUNC = '''
func bonus_line
    reserve 0
    push.int 0
    push.int 1
    push.int @bonus_line
    loadref preset[40]
    method Menu.winMsgOpenField
    pop 4
    push.int 1
    loadref preset[40]
    method Menu.winMsgCloseField
    pop 2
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

    t = once(t, 'push.int 50405', 'push.int @machine_greeting')

    t = once(t, 'func tako_machine\n    reserve 2\n', 'func tako_machine\n    reserve 2\n    call bonus_line\n')
    t = once(t, '\nfunc preprocess', NEW_TEXTS + '\nfunc preprocess')
    t = t.rstrip('\n') + '\n' + NEW_FUNC
    open(dst, 'w', encoding='utf-8', newline='\n').write(t)
    print('wrote', dst)


main()
