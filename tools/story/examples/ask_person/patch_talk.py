import sys
p = sys.argv[1]
s = open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
s = s.replace(nl, '\n')
s = s.replace('text @guide_hello "{07 00}I am the guide of this side room.{00}Ready to go back to the lab?{02}"', 'text @guide_hello "{07 00}Hello, traveller!{00}May I ask you something?{02}"')
a = s.index('func guide_talk')
b = s.index('    flag @rewarded', a)
s = s[:b] + '    lua "ask_person" 0              ; the mod\'s question, asked by the person (a mod_page from this talk)\n    cleartop 1\n    return\n' + s[b:]
open(p, 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))
