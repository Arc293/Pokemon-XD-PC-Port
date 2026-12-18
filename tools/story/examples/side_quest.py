"""Example story mod: a side quest with a NEW ROOM, a LUA function, people / chests / zones, a trainer battle, items, a gift and field hooks.

The healing machine in the lab's first floor (room D1_labo_1F) is the quest giver. The first time you talk to it, it asks you to
come along and sends you through a warp into a NEW room of the mod: a copy of the garage's basement (D1_garage_B1), an empty
room, with a script of its own. In that room the script asks the mod's Lua function `quest_check` how many Normal-type Pokemon
are in your party; the script shows one line or another from the answer and sends you back. The Lua function also writes the
result into two story flags of the mod's own (`quest_done`, `quest_result`), so the machine remembers it: every later talk, also
after saving and continuing, says what the Lua function found.

  python -I tools/story/xdscript.py extract <disc> <scratch>/bins
  python -I tools/story/xdscript.py decompile <scratch>/bins/D1_labo_1F.bin  <scratch>/D1_labo_1F.xds  --disc <disc>
  python -I tools/story/xdscript.py decompile <scratch>/bins/D1_garage_B1.bin <scratch>/D1_garage_B1.xds --disc <disc>
  python -I tools/story/xdscript.py decompile <scratch>/bins/D3_ship_B1_1.bin <scratch>/D3_ship_B1_1.xds --disc <disc>
  python -I tools/story/examples/side_quest.py <scratch>/D1_labo_1F.xds <scratch>/D1_garage_B1.xds <scratch>/out <scratch>/D3_ship_B1_1.xds
  python -I tools/story/xdscript.py mod <scratch>/out/lab.xds <scratch>/out/side_room.xds <scratch>/out/annex.xds \\
          --out <mods folder>/story-side-quest --name story-side-quest --disc <disc> --lua tools/story/examples/side_quest \\
          --objects tools/story/examples/side_quest/objects --data tools/story/examples/side_quest/data

Step 5 added what a room can hold (objects/side_room.json + the script words person @name and zone @name): a person (the guide, who sends you
back to the lab when you talk to her), an area zone (walk into the hall: a message, once), a chest (a SUPER POTION the game remembers), the
lab's music, and a door row.

Step 6 adds what a story script can DO (docs/modding/story-scripts.md "Battles, items and gifts"; "Hooks for the field"):
  - the guide now fights you (`trainer_battle @side_rival`: a trainer and a battle row the mod adds in data/side_battle.json) and, when you
    win, gives a SIDE GEL (`give_item`, an item the mod adds; `on_full` says "bag full") and an Eevee (`give_pokemon` from Lua);
  - the quest's second room, the ANNEX (a copy of a ship room that has NO text bank: its words are in texts/annex.json), starts the same
    battle from Lua (`start_battle`) and tells you how it went (`battle_won`);
  - Lua watches rooms, battles and steps (on_room_ready, on_battle_end, on_step) and answers the SIDE GEL when it is used from the bag
    (on_item_use).
The lab machine sends you to the annex once the first job is done.

The edits are made on YOUR decompiled copies (game data stays out of the repo). All the words are this example's own."""
import os
import sys


def say(name, indent='    '):
    """One message window of the text @name: open, wait for the player, close."""
    return ''.join(indent + line + '\n' for line in (
        'push.int 0', 'push.int 1', 'push.int @%s' % name, 'loadref preset[40]', 'method Menu.winMsgOpenField', 'pop 4',
        'push.int 1', 'loadref preset[40]', 'method Menu.winMsgCloseField', 'pop 2'))


LAB_TEXTS = '''
; --- added by the example: texts, flags of the mod's own, and a call into the mod's new room ---
text @invite "{07 00}I have a little job for you.{00}Come along to the side room!{02}"
text @done_some "{07 00}You did the job! The side room{00}found Normal-type POKeMON in your party.{02}"
text @done_none "{07 00}You did the job! The side room{00}found no Normal-type POKeMON.{02}"
flagbits @quest_result 4
'''

LAB_FUNC = '''
func quest_line
    reserve 0
    flag @quest_done
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr eq                         ; 1 = the quest is not done yet
    jz ql_done
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
''' + say('invite') + '''    push.int 1                      ; entrance 1 of the room
    floor @side_room                ; the new room's floor number (the game fills it in when mods load)
    loadref preset[38]
    method Floor.link_16            ; the warp: the game leaves this room here
    pop 3
    cleartop 0
    return
  ql_done:
    flag @annex_seen
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr eq                         ; 1 = the annex has not been visited yet
    jz ql_report
    flag @annex_seen
    method G.flagOn
    pop 1
    loadref preset[43]
    method Hero.moveInitEvent
    pop 1
    push.int 1                      ; entrance 1 of the annex
    floor @annex
    loadref preset[38]
    method Floor.link_16
    pop 3
    cleartop 0
    return
  ql_report:
    flag @quest_result
    method G.flagGet
    pop 1
    load reg[0]
    push.int 0
    expr gt
    jz ql_none
''' + say('done_some') + '''    jmp ql_close
  ql_none:
''' + say('done_none') + '''  ql_close:
    cleartop 0
    return
'''

ROOM_TEXTS = '''
newroom side_room                   ; this script is for a NEW room: a copy of the room named in the "script" line
; --- added by the example ---
text @found_some "{07 00}The Lua function looked at your party:{00}Normal-type POKeMON found!{02}"
text @found_none "{07 00}The Lua function looked at your party:{00}no Normal-type POKeMON here.{02}"
text @guide_hello "{07 00}I am the guide of this side room.{00}Ready to go back to the lab?{02}"
text @hall_hello "{07 00}You walked into the hall zone!{00}The game asked: zone @hall.{02}"
text @rival_intro "{07 00}Before you go: a small battle!{00}Show me what you have.{02}"
text @reward_text "{07 00}Well fought! Take this SIDE GEL{00}and a little friend.{02}"
text @full_text "{07 00}Your bag is full: no SIDE GEL.{00}Make room and talk to me again.{02}"
text @lost_text "{07 00}Not this time. Come back{00}and try again!{02}"
person @guide                       ; a person of objects/side_room.json: listed in the room's people table so her talk script runs
flagbits @hall_seen 1
flagbits @chest_seen 1
flagbits @rewarded 1
'''

ROOM_FUNC = '''
func side_visit
    reserve 0
    push.int 90                     ; let the room fade in first
    method G.threadSwitch
    pop 1
    lua "quest_check" 0             ; the mod's Lua function: how many party members are of type 0 (Normal)? (-1: not in the room)
    load reg[0]
    push.int 0
    expr gt
    jz sv_none
''' + say('found_some') + '''    jmp sv_close
  sv_none:
''' + say('found_none') + '''  sv_close:
    cleartop 0
    return

func guide_talk                     ; the person's talk script (objects/side_room.json "talk")
    reserve 1
''' + say('guide_hello') + '''    flag @rewarded
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr gt
    jnz gt_back                     ; already rewarded: no second battle
''' + say('rival_intro') + '''    trainer_battle @side_rival      ; a battle row the mod adds (data/side_battle.json); the game's own fade and wait
    battle_won                      ; reg[0] = 1 when the player's side won
    load reg[0]
    push.int 0
    expr gt
    jz gt_lost
    flag @rewarded
    method G.flagOn
    pop 1
    give_item @side_gel 2 on_full gt_full   ; an item the mod adds; jumps when it did not all fit
    lua "quest_gift" 0              ; Lua gives the Eevee (give_pokemon) and logs what the game answered
''' + say('reward_text') + '''    jmp gt_back
  gt_full:
''' + say('full_text') + '''    jmp gt_back
  gt_lost:
''' + say('lost_text') + '''  gt_back:
    push.int 1                      ; back to the lab (floor 7), entrance 1
    push.int 7
    loadref preset[38]
    method Floor.link_16
    pop 3
    cleartop 1
    return

func chest_watch                    ; once the chest's flag (set by the game when the chest is taken) is seen, tell the Lua function once
    reserve 0
    flag @gift_taken
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr gt
    jz cw_done
    flag @chest_seen
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr gt
    jnz cw_done
    flag @chest_seen
    method G.flagOn
    pop 1
    lua "chest_report" 1
  cw_done:
    cleartop 0
    return

func zone_watch                     ; asked once a frame from hero_main: has the hero walked into the area zone "hall"?
    reserve 0
    flag @hall_seen
    method G.flagTest
    pop 1
    load reg[0]
    push.int 0
    expr eq                         ; 1 = not seen yet
    jz zw_done
    zone @hall                      ; the port answers: 1 when the hero stands inside the zone
    load reg[0]
    push.int 0
    expr gt
    jz zw_done
    flag @hall_seen
    method G.flagOn
    pop 1
''' + say('hall_hello') + '''  zw_done:
    cleartop 0
    return
'''

ANNEX_TEXTS = '''
newroom annex                       ; a NEW room: a copy of a ship room that has no text bank (its words are shipped as texts/annex.json)
; --- added by the example ---
text @annex_hello "{07 00}This is the annex. The room's text{00}comes from a bank the mod added.{02}"
text @annex_fight "{07 00}A Lua function starts a battle{00}with the side rival. Ready?{02}"
text @annex_won "{07 00}You won the battle the Lua function{00}started. Back to the lab!{02}"
text @annex_lost "{07 00}You did not win this time.{00}Back to the lab!{02}"
'''

ANNEX_FUNC = '''
func annex_visit
    reserve 0
    push.int 90                     ; let the room fade in first
    method G.threadSwitch
    pop 1
''' + say('annex_hello') + say('annex_fight') + '''    lua "annex_battle" 0            ; Lua: start_battle("side_rival"); the battle runs when the Lua function returns
    battle_won
    load reg[0]
    push.int 0
    expr gt
    jz av_lost
''' + say('annex_won') + '''    jmp av_back
  av_lost:
''' + say('annex_lost') + '''  av_back:
    push.int 1                      ; back to the lab (floor 7), entrance 1
    push.int 7
    loadref preset[38]
    method Floor.link_16
    pop 3
    cleartop 0
    return
'''


def once(text, old, new):
    if text.count(old) != 1:
        sys.exit('the decompiled script does not hold %r exactly once (%d times): is this the right room?' % (old, text.count(old)))
    return text.replace(old, new)


def main():
    lab_src, room_src, out = sys.argv[1:4]
    annex_src = sys.argv[4] if len(sys.argv) > 4 else None
    os.makedirs(out, exist_ok=True)
    t = open(lab_src, encoding='utf-8').read()
    t = once(t, 'func tako_machine\n    reserve 2\n', 'func tako_machine\n    reserve 2\n    call quest_line\n')
    t = once(t, '\nfunc preprocess', LAB_TEXTS + '\nfunc preprocess')
    t = t.rstrip('\n') + '\n' + LAB_FUNC
    open(os.path.join(out, 'lab.xds'), 'w', encoding='utf-8', newline='\n').write(t)

    r = open(room_src, encoding='utf-8').read()
    r = once(r, '\nfunc preprocess', ROOM_TEXTS + '\nfunc preprocess')
    r = once(r, 'func hero_main\n    reserve 1\n', 'func hero_main\n    reserve 1\n    call side_visit\n')

    r = once(r, '    method Hero.moveMain  ; Hero.moveMain(arg-1)\n    pop 1\n',
             '    method Hero.moveMain  ; Hero.moveMain(arg-1)\n    pop 1\n    call zone_watch\n    call chest_watch\n')
    r = r.rstrip('\n') + '\n' + ROOM_FUNC
    open(os.path.join(out, 'side_room.xds'), 'w', encoding='utf-8', newline='\n').write(r)
    names = 'lab.xds and side_room.xds'
    if annex_src:
        a = open(annex_src, encoding='utf-8').read()
        a = once(a, '\nfunc preprocess', ANNEX_TEXTS + '\nfunc preprocess')
        a = once(a, 'func hero_main\n    reserve 1\n', 'func hero_main\n    reserve 1\n    call annex_visit\n')
        a = a.rstrip('\n') + '\n' + ANNEX_FUNC
        open(os.path.join(out, 'annex.xds'), 'w', encoding='utf-8', newline='\n').write(a)
        names += ' and annex.xds'
    print('wrote', names, 'in', out)


main()
