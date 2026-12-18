"""No-disc test of the story tool's battle / item / gift words: python -I tools/story/test_actions.py  (exit 0 = pass).
The stand-in numbers must be the same as Tiga_BattlePlaceholder / Tiga_ItemPlaceholder / Tiga_SpeciesPlaceholder in engine/formats/tiga_check.c
(mods_test checks that they are the flag hash with 0x7A / 0x79 / 0x78 in front)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tigafmt
import xds

ok = True


def check(cond, what):
    global ok
    print('ok  ' if cond else 'FAIL', what)
    ok &= bool(cond)


def ops_of(body):
    text = 'xds 1\nscript test_room\nftbl_id 0x1\nfunc main\n' + body + '    return\n'
    s = xds.parse_text(text, xds.Cmds())
    return s, [(it[1], it[2]) for it in s.items if it[0] == 'op']


h = tigafmt.flag_placeholder('rival') & 0xFFFFFF
check(tigafmt.battle_placeholder('rival') == 0x7A000000 | h and tigafmt.item_placeholder('rival') == 0x79000000 | h and
      tigafmt.species_placeholder('rival') == 0x78000000 | h, 'stand-ins: the flag hash with 0x7A / 0x79 / 0x78 in front')

s, ops = ops_of('    trainer_battle @rival\n    trainer_battle 268\n')
check(s.refs_battle == {'rival': 5}, 'trainer_battle @name names a battle of the mod')
check(ops[:6] == [('push.int', [0]), ('push.int', [1]), ('push.int', [tigafmt.battle_placeholder('rival')]), ('loadref', ops[3][1]),
                  ('method', [42, 16]), ('pop', [4])], 'trainer_battle: Fight.scriptEncount(object, id, fade 1, noFade 0), pop 4')
check(ops[6:9] == [('push.int', [0]), ('push.int', [1]), ('push.int', [268])], 'trainer_battle with a number pushes that number')

s, ops = ops_of('    give_item @gel 2\n')
check(ops[0] == ('push.int', [2]) and ops[1] == ('push.int', [tigafmt.item_placeholder('gel')]) and ops[3] == ('method', [43, 27]) and ops[4] == ('pop', [3]),
      'give_item: Hero.scriptAddItem(object, item, count), pop 3')
check(s.refs_item == {'gel': 5}, 'give_item @name names an item of the mod')

s, ops = ops_of('    give_item 18 1 on_full fail\n    return\n  fail:\n')
names = [o for o, _ in ops]
check(names[4:9] == ['pop', 'load', 'push.int', 'expr', 'jnz'], 'give_item ... on_full: reg[0] != 0 jumps to the label')

try:
    ops_of('    give_item 18 0\n')
    check(False, 'give_item with count 0 is refused')
except tigafmt.FormatError as e:
    check('count' in str(e), 'give_item with count 0 is refused: ' + str(e))

s, ops = ops_of('    give_pokemon @pal 8 33 0 0 0 party_only on_full a on_pc b\n    return\n  a:\n  b:\n')
pushed = [v[0] for o, v in ops if o == 'push.int'][:7]
check(pushed == [1, 0, 0, 0, 33, 8, tigafmt.species_placeholder('pal')], 'give_pokemon: 7 arguments pushed last first (flags, m4..m1, level, species)')
check(('method', [0, 0x101]) in ops and ('pop', [7]) in ops, 'give_pokemon is the global command 0x101, pop 7')
check(sum(1 for o, _ in ops if o == 'jnz') == 2, 'give_pokemon: on_full and on_pc each jump')
check(s.refs_species == {'pal': 5}, 'give_pokemon @name names a Pokemon of the mod')

s, ops = ops_of('    give_pokemon 133 5\n')
check([v[0] for o, v in ops if o == 'push.int'][:7] == [0, 0, 0, 0, 0, 5, 133], 'give_pokemon without moves: 0, 0, 0, 0 and no party_only')
for bad in ('    give_pokemon 133 0\n', '    give_pokemon 133 101\n'):
    try:
        ops_of(bad)
        check(False, 'a level outside 1 to 100 is refused')
    except tigafmt.FormatError:
        check(True, 'a level outside 1 to 100 is refused')

s, ops = ops_of('    battle_won\n')
check(ops[0] == ('method', [0, 0x102]), 'battle_won is the global command 0x102')

s3, ops3 = ops_of('    give_shadow_pokemon 81 on_full a on_have b\n    return\n  a:\n  b:\n')
pushed = [v[0] for o, v in ops3 if o == 'push.int'][:2]
check(pushed == [0, 81] and ('method', [0, 0x103]) in ops3 and ('pop', [2]) in ops3, 'give_shadow_pokemon is the global command 0x103: level (0 = its own) then the Shadow row, pop 2')
check(sum(1 for o, _ in ops3 if o == 'jnz') == 2, 'give_shadow_pokemon: on_full and on_have each jump')
s3, ops3 = ops_of('    give_shadow_pokemon 5 level 30\n')
check([v[0] for o, v in ops3 if o == 'push.int'][:2] == [30, 5], 'give_shadow_pokemon with a level')
s3, ops3 = ops_of('    wild_battle 2 133 7\n')
check([v[0] for o, v in ops3 if o == 'push.int'][:3] == [7, 133, 2] and ('method', [0, 0x104]) in ops3 and ('pop', [3]) in ops3, 'wild_battle is the global command 0x104: level, species, spot')
for bad in ('    give_shadow_pokemon 5 level 0\n', '    wild_battle 2 133 101\n'):
    try:
        ops_of(bad)
        check(False, 'a level outside 1 to 100 is refused (shadow / wild)')
    except tigafmt.FormatError:
        check(True, 'a level outside 1 to 100 is refused (shadow / wild)')
s2, ops2 = ops_of('    wild_battle 1 @pal 9\n')
check(s2.refs_species == {'pal': 5}, 'wild_battle @name names a Pokemon of the mod')


cmds = xds.Cmds()
blob = tigafmt.build_bin(s)
text = xds.write_text(tigafmt.parse_bin(blob), cmds, 'x')
check('G.battleWon' in text and tigafmt.build_bin(xds.parse_text(text, cmds)) == blob, 'decompile names G.battleWon and the text compiles back to the same bytes')


xds.set_value_names({'item': {4: 'MADE UP BALL'}, 'species': {133: 'MADE UP MON'}})
check(xds._value_name('Hero.scriptAddItem', ['4', '1']) == '= item MADE UP BALL', 'a call that takes an item shows its name')
check(xds._value_name('G.giftPokemon', ['133', '5', '0', '0', '0', '0', '0']) == '= species MADE UP MON', 'a gift shows the species name')
check(xds._value_name('G.wildBattle', ['1', '133', '4']) == '= species MADE UP MON', 'a wild battle shows the species name (its second argument)')
check(xds._value_name('Hero.scriptAddItem', ['999', '1']) == '' and xds._value_name('Menu.winMsgOpenField', ['1']) == '', 'an unknown number or another call shows nothing')
xds.set_value_names({})


check(tigafmt.song_placeholder('rival') == 0x77000000 | h, 'stand-ins: a song is the flag hash with 0x77 in front')
s, ops = ops_of('    song @room_theme\n')
check(s.refs_song == {'room_theme': 5} and ('push.int', [tigafmt.song_placeholder('room_theme')]) in ops, 'song @name pushes the stand-in number of a song of the mod')

sys.exit(0 if ok else 1)
