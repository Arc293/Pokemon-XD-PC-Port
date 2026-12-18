import sys
p = sys.argv[1]
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace(nl, '\n')
s = s.replace('text @guide_hello "{07 00}I am the guide of this side room.{00}Ready to go back to the lab?{02}"', 'text @guide_hello "{07 00}Care for a spin on the little slot machine?{02}"')
a = s.index('func guide_talk')
b = s.index('    flag @rewarded', a)
s = s[:b] + '    lua "play_slot" 0               ; the mod\'s minigame screen: the call waits, the answer is the coins won (see minigame.md)\n    cleartop 1\n    return\n' + s[b:]
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
