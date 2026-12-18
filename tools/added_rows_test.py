"""Tests of the "add entries" work (docs/MODDING.md "Adding entries", docs/MODDING_NEXT.md part A, save safety).
No game data in this file: the disc comes from tools/linux/win_run.ps1's default (or XD_DISC), every run has its own settings,
card, cache and data folders under <out> (never the player's), muted, off screen, one game at a time.

  python tools/added_rows_test.py --exe <xd.exe> --tool <xd_data_mods.exe> --out <folder> list
      the example mod through xd_data_mods: the rows, their numbers, the mod -> numbers map, the grown tables
  python tools/added_rows_test.py ... dex
      the PC tables' rows in the running game (tools/added_rows_probes.txt): the new species' own height / weight / Pokedex texts,
      the new move's category, the Metronome hook
  python tools/added_rows_test.py ... battle
      the opening simulation battle with the example mod on and our first Pokemon = the new species, first move = the new
      move (a data mod of the test), against the plain run (RNG log must equal main's: --main-rng <rng.txt>)
  python tools/added_rows_test.py ... labels
      stable labels (docs/modding/labels.md): the example mod's rows have labels in --ids; the official rows' labels from the disc
      (--labels species|move|item); a second mod with a label of its own
  python tools/added_rows_test.py ... old --old-exe <xd.exe from before labels>
      a save made BEFORE labels (the older program, two mods) still CONTINUEs with this build (same numbers); then with the two mods in
      the other order (the numbers swap): the save's numbers are remapped by label (a backup first, party slot 2 still the new species),
      back again, and refused without the mods (card unchanged)
  python tools/added_rows_test.py ... save
      New Game with the mod, the new species given to the party by the dev menu, the game's own save; then CONTINUE with the
      mod (loads), CONTINUE without it (refused, card unchanged), and a save without a setup file without the mod (the guard)
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DISC = ''
EXAMPLE = os.path.join(REPO, 'tools', 'examples', 'data_mods', 'add-zorblat')

NEWGAME_INPUT = ('2800:a,2900:a,3000:a,3100:a,3200:a,3300:a,3400:a,3500:a,3600:a,3700:a,3800:a,3900:a,4000:a,4300:a,4450:a,'
                 '4520:up,4560:a,4760:down,4810:a,4860:a')

CONTINUE_SHORT = ','.join('%d:a' % f for f in range(2800, 4200, 100)) + ',4500:up,4550:a,4600:up,4650:a'
AFTER_SAVE = ','.join('%d:a' % f for f in range(5660, 6700, 90))

CONTINUE_INPUT = (','.join('%d:a' % f for f in range(2800, 4200, 100)) + ',' +
                  ','.join('%d:up,%d:a' % (f, f + 50) for f in range(4500, 5100, 100)))


def settings_with(run_dir, mods):
    settings = os.path.join(run_dir, 'settings')
    if os.path.isdir(os.path.join(settings, 'mods')):
        shutil.rmtree(os.path.join(settings, 'mods'))
    os.makedirs(settings, exist_ok=True)
    open(os.path.join(settings, 'settings.ini'), 'w').write('format = 1\npreset = original\n')
    ids = []
    for mod in mods:
        shutil.copytree(mod, os.path.join(settings, 'mods', os.path.basename(mod)))
        ids.append(os.path.basename(mod))
    ini = os.path.join(settings, 'mods.ini')
    if ids:
        open(ini, 'w').write('profile = default\n\n[profile default]\n' + ''.join('%s = on\n' % i for i in ids))
    elif os.path.exists(ini):
        os.remove(ini)
    return settings


def run_game(a, run_dir, label, mods, pairs, keep_card=True, timeout=240):
    """One xd.exe run; returns (exit code, err.log text). Logs kept as <label>.err.log in the run folder."""
    settings_with(run_dir, mods)
    cmd = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(REPO, 'tools', 'linux', 'win_run.ps1'),
           os.path.abspath(a.exe), run_dir, 'TIMEOUT=%d' % timeout, 'CACHE=' + os.path.join(a.out, 'cache'),
           'KEEP_CARD=%d' % (1 if keep_card else 0), 'XD_DISC=' + DISC] + pairs
    code = subprocess.run(cmd).returncode
    err = open(os.path.join(run_dir, 'err.log'), errors='replace').read() + open(os.path.join(run_dir, 'out.log'), errors='replace').read()
    open(os.path.join(run_dir, label + '.log'), 'w', encoding='utf-8').write(err)
    try:
        code = int(open(os.path.join(run_dir, 'exit.txt')).read().strip())
    except (OSError, ValueError):
        pass
    return code, err


def lines(text, *needles):
    return [l for l in text.split('\n') if any(n in l for n in needles)]


def card_digest(run_dir):
    h = hashlib.sha256()
    card = os.path.join(run_dir, 'card')
    for root, _, names in sorted(os.walk(card)):
        for n in sorted(names):
            if root.replace(card, '').strip(os.sep).startswith('playthroughs') or n.endswith('.lock'):
                continue
            h.update(os.path.relpath(os.path.join(root, n), card).encode())
            h.update(open(os.path.join(root, n), 'rb').read())
    return h.hexdigest()[:16]


def do_list(a):
    run_dir = os.path.abspath(os.path.join(a.out, 'list'))
    settings = settings_with(run_dir, [EXAMPLE])
    env = dict(os.environ, XD_SETTINGS_DIR=settings)
    for flag in ('--mods', '--ids'):
        print('=== xd_data_mods --%s' % flag.strip('-'))
        out = subprocess.run([a.tool, DISC, flag, os.path.join(settings, 'mods'), os.path.join(settings, 'mods.ini')], env=env,
                             capture_output=True, text=True)
        print(out.stdout, out.stderr)
    return 0


def do_battle(a):
    base = [sys.executable, os.path.join(REPO, 'tools', 'script_mod_battle.py'), '--exe', a.exe, '--out', os.path.join(a.out, 'battle')]
    for label, extra in (('plain', []),
                         ('zorblat', ['--mod', EXAMPLE, '--first-species', 'Zorblat', '--first-move', 'Zap Test']),
                         ('zorblat_species_only', ['--mod', EXAMPLE, '--first-species', 'Zorblat'])):
        print('=== battle run', label)
        subprocess.run(base + ['--label', label] + extra)
    compare = os.path.join(a.out, 'battle')
    print('=== plain vs plain (this build) vs main')
    if a.main_rng:
        ra = open(os.path.join(compare, 'plain', 'rng.txt')).read().splitlines()
        rb = open(a.main_rng).read().splitlines()
        n = min(len(ra), len(rb))
        first = next((i for i in range(n) if ra[i] != rb[i]), None)
        print('RNG lines: %d (this build, no mod) vs %d (main): first %d compared: %s' %
              (len(ra), len(rb), n, 'IDENTICAL' if first is None else 'first difference at line %d' % first))
    subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'script_mod_battle.py'), '--compare',
                    os.path.join(compare, 'plain'), os.path.join(compare, 'zorblat')])
    return 0


def do_save(a):
    run_dir = os.path.abspath(os.path.join(a.out, 'save'))
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(run_dir)
    common = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0']
    species = a.species
    print('=== 1. New Game with the mod on, the new species given to the party, the game saves')
    code, err = run_game(a, run_dir, 'newgame', [EXAMPLE],
                         common + ['XD_INPUT_SCRIPT=%s,%s,7000:exit' % (NEWGAME_INPUT, AFTER_SAVE),
                                   'XD_DEV_ACTIONS=5500:give %d 7,5600:save' % species])
    print('exit', code)
    for l in lines(err, '[mods] added', '[mods] message bank', '[mods] pokemon_data grown', '[dev menu] give', '[dev menu] save', 'setup',
                   '[save guard]', 'problem'):
        print(l)
    pt = os.path.join(run_dir, 'card', 'playthroughs')
    for root, _, names in os.walk(pt):
        for n in names:
            if n.endswith('.json'):
                text = open(os.path.join(root, n)).read()
                print('setup file', n, '->', 'added_rows present' if 'added_rows' in text else 'NO added_rows')
                print(''.join(l for l in text.splitlines(True) if 'added_rows' in l or '"mod"' in l or '"mods"' in l))
    digest = card_digest(run_dir)
    print('card digest after the save', digest)
    print('=== 2. CONTINUE with the mod on: loads (party slot 1 = the new species)')
    probes = os.path.join(run_dir, 'party_probes.txt')
    shutil.copy(os.path.join(REPO, 'tools', 'party_probes.txt'), probes)
    code, err = run_game(a, run_dir, 'continue_with', [EXAMPLE],
                         common + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT, 'XD_STATE_PROBES=' + probes.replace(os.sep, '/'),
                                   'XD_STATE_FRAMES=5200-5900/100', 'XD_STATE_OUT=' + os.path.join(run_dir, 'state_with.txt').replace(os.sep, '/')])
    print('exit', code)
    for l in lines(err, '[mods] added', '[playthrough] CONTINUE', 'continue:', '[save guard]', 'STUCK'):
        print(l)
    state = open(os.path.join(run_dir, 'state_with.txt')).read() if os.path.exists(os.path.join(run_dir, 'state_with.txt')) else ''
    print(''.join(l for l in state.splitlines(True) if l.startswith('party1 ') or l.startswith('party2') or l.startswith('frame 5900')) or 'no state')
    print('card digest', card_digest(run_dir), '(same as above: %s)' % (card_digest(run_dir) == digest))
    print('=== 3. CONTINUE without the mod: refused before the card is read, no crash, card unchanged')
    code, err = run_game(a, run_dir, 'continue_without', [],
                         common + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT, 'XD_STATE_PROBES=' + probes.replace(os.sep, '/'),
                                   'XD_STATE_FRAMES=5200-5900/100', 'XD_STATE_OUT=' + os.path.join(run_dir, 'state_without.txt').replace(os.sep, '/')])
    print('exit', code)
    for l in lines(err, '[playthrough] CONTINUE', '[playthrough] the save', '[card] no memory card', '[save guard]', 'STUCK', 'crash', 'Exception'):
        print(l[:700])
    print('card digest', card_digest(run_dir), '(same as above: %s)' % (card_digest(run_dir) == digest))
    print('=== 4. a save without a setup file, no mod: the guard at the card read stops it')
    for root, _, names in os.walk(os.path.join(run_dir, 'card', 'playthroughs')):
        for n in names:
            if n.endswith('.json'):
                os.rename(os.path.join(root, n), os.path.join(root, n + '.off'))
    code, err = run_game(a, run_dir, 'guard', [],
                         common + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT])
    print('exit', code)
    for l in lines(err, '[save guard]', 'STUCK', 'crash'):
        print(l[:900])
    print('card digest', card_digest(run_dir), '(same as above: %s)' % (card_digest(run_dir) == digest))
    return 0


def do_dexflags(a):
    """Own Pokedex marks (mods-species): CONTINUE the save mode's card with the mod on, mark species by the dev menu's "zukan <species> <0|1|2>",
    and read the flag words: which bits change for the new species (own flags, the end of the list) and for the species it copies (none)."""
    run_dir = os.path.abspath(os.path.join(a.out, 'save'))
    probes = os.path.join(run_dir, 'flag_probes.txt')
    open(probes, 'w').write('flags         now_savedata_ptr->+0x10790  u32 428  gc=0x0,0x10790' + chr(10))
    common = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0']
    digest = card_digest(run_dir)
    res = {}
    for label, dev in (('A_nothing', ''), ('B_new_species_seen_caught', '5400:zukan %d 1' % a.species), ('C_copy_species_seen_caught', '5400:zukan 133 1'),
                       ('D_new_species_seen_only', '5400:zukan %d 0' % a.species)):
        out = os.path.join(run_dir, 'flags_%s.txt' % label)
        pairs = common + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT, 'XD_STATE_PROBES=' + probes.replace(os.sep, '/'), 'XD_STATE_FRAMES=5900',
                          'XD_STATE_OUT=' + out.replace(os.sep, '/')] + (['XD_DEV_ACTIONS=' + dev] if dev else [])
        code, err = run_game(a, run_dir, 'flags_' + label, [EXAMPLE], pairs)
        print(label, 'exit', code, [l[:120] for l in lines(err, '[dev menu] zukan', 'zukan')])
        res[label] = open(out).read() if os.path.exists(out) else ''

    def vals(t):
        for ln in t.splitlines():
            if ln.startswith('flags'):
                return [int(x, 16) for x in ln.split()[1:]]
        return []
    base = vals(res['A_nothing'])
    print('flag words read:', len(base))
    for label in list(res)[1:]:
        v = vals(res[label])
        bits = [i * 32 + b for i, (x, y) in enumerate(zip(base, v)) for b in range(32) if (x ^ y) >> b & 1]
        print(label, '-> changed bits (word*32 + bit):', bits)
    print('card digest', card_digest(run_dir), '(same as before: %s)' % (card_digest(run_dir) == digest))
    return 0


def do_dexown(a):
    """Own Pokedex flags (mods-species), one New Game, no save needed. The example mod's species copies JOLTEON here (a Pokemon the player does
    not have), with "dex": "own". The dev action "flagget" prints what the game reads for flags, before and after the new species is given and its two
    own flags (2324 seen, 2325 caught) are set by the dev action "flag": they change, Jolteon's own (141, 527) stay 0 (they are not shared).
    (The game's own marking writes the flag of species 0 whatever the species: docs/MODDING_NEXT.md "Species assets", so `zukan` can't be used.)"""
    run_dir = os.path.abspath(os.path.join(a.out, 'dexown'))
    shutil.rmtree(run_dir, ignore_errors=True)
    os.makedirs(run_dir)
    folder = os.path.join(run_dir, 'mods_src_own', os.path.basename(EXAMPLE))
    shutil.copytree(EXAMPLE, folder)
    for root, _, names in os.walk(os.path.join(folder, 'data')):
        for n in names:
            f = os.path.join(root, n)
            text = open(f, encoding='utf-8').read().replace('"copy": "Eevee"', '"copy": "Jolteon"')
            open(f, 'w', encoding='utf-8', newline=chr(10)).write(text)
    ids = '2324 2325 141 527 0'
    dev = '5450:flagget %s,5500:give %d 7,5560:flag 2324 1,5580:flag 2325 1,5650:flagget %s' % (ids, a.species, ids)
    pairs = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0', 'XD_INPUT_SCRIPT=%s,7000:exit' % NEWGAME_INPUT, 'XD_DEV_ACTIONS=' + dev]
    code, err = run_game(a, run_dir, 'dex_own', [folder], pairs, keep_card=False)
    print('exit', code)
    for l in lines(err, '[mods] added: flag_data', '[mods] flag_data grown', '[dev menu] flag ', '[dev menu] give', 'problem'):
        print('  ', l[:170])
    return 0


def do_cont(a):
    """CONTINUE the card the `save` mode made (with another, e.g. the previous, xd.exe) with THIS xd.exe and the same mod on: the save must load
    (party slot 2 = the new species, its move) and the card stay byte for byte as it was. Put back the setup file the `save` mode's last step renamed."""
    run_dir = os.path.abspath(os.path.join(a.out, 'save'))
    for root, _, names in os.walk(os.path.join(run_dir, 'card', 'playthroughs')):
        for n in names:
            if n.endswith('.json.off'):
                os.rename(os.path.join(root, n), os.path.join(root, n[:-4]))
    digest = card_digest(run_dir)
    probes = os.path.join(run_dir, 'party_probes.txt')
    shutil.copy(os.path.join(REPO, 'tools', 'party_probes.txt'), probes)
    code, err = run_game(a, run_dir, 'cont', [EXAMPLE], ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0', 'XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT,
                         'XD_STATE_PROBES=' + probes.replace(os.sep, '/'), 'XD_STATE_FRAMES=5800-5900/100', 'XD_STATE_OUT=' + os.path.join(run_dir, 'state_cont.txt').replace(os.sep, '/')])
    print('exit', code)
    for l in lines(err, '[playthrough] CONTINUE', '[save guard]', 'STUCK', 'labels: '):
        print(l[:300])
    state = open(os.path.join(run_dir, 'state_cont.txt')).read() if os.path.exists(os.path.join(run_dir, 'state_cont.txt')) else ''
    print(''.join(l for l in state.splitlines(True) if l.startswith('party1 ') or l.startswith('party2') or l.startswith('party3')) or 'no state')
    print('card digest same as before:', card_digest(run_dir) == digest)
    return 0


ROUTES = {
    'party': ('5500:y,5600:a,5700:down,5750:a,5850:a,6000:right,6100:right,6200:a,6350:b,6450:right,6550:right,6650:b,6750:b,6850:b',
              [5680, 5790, 5980, 6080, 6180, 6300], 7000),
    'pda': ('5500:y,5600:down,5700:a,6000:a,6200:down,6300:down,6400:a,6550:right,6650:right,6750:right,6900:down,7000:b',
            [6150, 6250, 6350, 6500, 6620, 6720, 6820], 7100),
    'pda_wave': ('5500:y,5600:down,5700:a,6000:a,6200:down,6300:down,6400:a,6550:right,6700:a', [6450, 6690, 6710, 6725, 6745, 6780], 7100),
}


def do_menus(a):
    """The party list / summary and the Strategy Memo with the new species (the CONTINUEd card of `save`, the mod on): pictures into <out>/save/shots_<route>;
    the PDA routes also run with XD_AUDIO_DUMP so the cry on the Memo's page can be heard (cry_<route>.wav)."""
    run_dir = os.path.abspath(os.path.join(a.out, 'save'))
    common = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0']
    for name in a.routes.split(','):
        script, shots, exit_at = ROUTES[name]
        shot_dir = os.path.join(run_dir, 'shots_' + name)
        os.makedirs(shot_dir, exist_ok=True)
        dev = '5300:flag 1009 1,5350:zukan %d 1' % a.species if name.startswith('pda') else ''
        pairs = common + ['XD_INPUT_SCRIPT=%s,%s,%d:exit' % (CONTINUE_SHORT, script, exit_at), 'XD_SHOT_FRAMES=' + ','.join(map(str, shots)),
                          'XD_SHOT_DIR=' + shot_dir.replace(os.sep, '/'), 'XD_AUDIO_DUMP=' + os.path.join(run_dir, 'cry_%s.wav' % name).replace(os.sep, '/')]
        if dev:
            pairs.append('XD_DEV_ACTIONS=' + dev)
        code, err = run_game(a, run_dir, 'menus_' + name, [EXAMPLE], pairs)
        print(name, 'exit', code, 'pictures in', shot_dir)
    return 0


PAD_MOD = {
    'mod.json': '{\n  "id": "aaa-pad",\n  "name": "Pad",\n  "version": "1.0",\n  "author": "Test",\n  "description": "Adds one species, to move the numbers of other mods.",\n'
                '  "game": "GXXE01",\n  "label_namespace": "test.pad",\n  "applies": "new_playthrough"\n}\n',
    'data/add.json': '{ "add": { "pokemon": { "Padmon": { "copy": "Eevee", "text": { "name": "Padmon" } } } } }\n',
}


def make_pad_mod(a):
    folder = os.path.join(a.out, 'mods_src', 'aaa-pad')
    if os.path.isdir(folder):
        shutil.rmtree(folder)
    for rel, text in PAD_MOD.items():
        path = os.path.join(folder, *rel.split('/'))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        open(path, 'w', newline='\n').write(text)
    return folder


def setup_text(run_dir):
    for root, _, names in os.walk(os.path.join(run_dir, 'card', 'playthroughs')):
        for n in names:
            if n.endswith('.json'):
                return open(os.path.join(root, n), encoding='utf-8').read()
    return ''


def party2(run_dir, name):
    path = os.path.join(run_dir, name)
    if not os.path.exists(path):
        return None
    last = None
    for l in open(path).read().splitlines():
        parts = l.split()
        if len(parts) == 2 and parts[0] == 'party2':
            try:
                last = int(parts[1], 16)
            except ValueError:
                pass
    return last


def do_labels(a):
    run_dir = os.path.abspath(os.path.join(a.out, 'labels'))
    pad = make_pad_mod(a)
    settings = settings_with(run_dir, [EXAMPLE, pad])
    env = dict(os.environ, XD_SETTINGS_DIR=settings)
    out = subprocess.run([a.tool, DISC, '--ids', os.path.join(settings, 'mods'), os.path.join(settings, 'mods.ini')], env=env, capture_output=True, text=True).stdout
    print(out)
    ok = True
    for want in ('"label": "species:example.zorblat/zorblat"', '"label": "move:example.zorblat/zap-test"', '"label": "species:test.pad/padmon"'):
        found = want in out
        print('ok  ' if found else 'FAIL', 'ids has', want)
        ok &= found
    for kind, probe in (('species', 'species:base/eevee'), ('move', 'move:base/tackle'), ('item', 'item:base/')):
        res = subprocess.run([a.tool, DISC, '--labels', kind], env=env, capture_output=True, text=True)
        lines = [l for l in res.stdout.splitlines() if l.startswith(kind + ':base/')]
        found = len(lines) > 50 and any(l.startswith(probe) for l in lines)
        print('ok  ' if found else 'FAIL', '--labels %s: %d official labels (%s...)' % (kind, len(lines), ' | '.join(lines[:3])), res.stderr.strip())
        ok &= found
    return 0 if ok else 1


def do_old(a):
    """A save made before labels (the older program), continued with this build: same numbers, then the numbers swapped (remap), back, refused."""
    if not a.old_exe:
        print('--old-exe <an xd.exe from before labels> is needed')
        return 2
    run_dir = os.path.abspath(os.path.join(a.out, 'old'))
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(run_dir)
    pad = make_pad_mod(a)
    common = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0']
    probes = os.path.join(run_dir, 'party_probes.txt')
    shutil.copy(os.path.join(REPO, 'tools', 'party_probes.txt'), probes)
    ok = True

    def check(cond, what):
        nonlocal ok
        print('ok  ' if cond else 'FAIL', what)
        ok &= bool(cond)

    def cont(label, mods, state):
        out_state = os.path.join(run_dir, state).replace(os.sep, '/')
        return run_game(a, run_dir, label, mods, common + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT, 'XD_STATE_PROBES=' + probes.replace(os.sep, '/'),
                                                         'XD_STATE_FRAMES=5200-5900/100', 'XD_STATE_OUT=' + out_state])

    print('=== 1. the OLDER program: New Game with the two mods (Zorblat = 415, Padmon = 416), the new species given, the game saves')
    new_exe = a.exe
    a.exe = os.path.abspath(a.old_exe)
    code, err = run_game(a, run_dir, 'old_newgame', [EXAMPLE, pad],
                         common + ['XD_INPUT_SCRIPT=%s,%s,7000:exit' % (NEWGAME_INPUT, AFTER_SAVE), 'XD_DEV_ACTIONS=5500:give %d 7,5600:save' % a.species])
    a.exe = new_exe
    text = setup_text(run_dir)
    print('exit', code, '|', ' '.join(lines(err, '[mods] added')[:3]))
    check('added_rows' in text and '"label"' not in text, 'the older program wrote a setup file with added rows and NO labels')
    digest = card_digest(run_dir)

    print('=== 2. this build, the same two mods in the same order: loads as before')
    code, err = cont('old_continue_same', [EXAMPLE, pad], 'state_same.txt')
    print('exit', code, '|', ' '.join(lines(err, '[playthrough] CONTINUE', 'labels:', '[save guard]')))
    check('labels:' not in err and '[save guard]' not in err and 'CONTINUE refused' not in err, 'no remap, no refusal, no guard')
    check(party2(run_dir, 'state_same.txt') == a.species, 'party slot 2 (where the dev menu gave it) is the new species (%s)' % party2(run_dir, 'state_same.txt'))
    check(card_digest(run_dir) == digest, 'the card is unchanged')

    print('=== 3. this build, the two mods in the OTHER order (Padmon = 415, Zorblat = 416): remapped by mod + name (the file has no labels)')
    code, err = cont('old_continue_swapped', [pad, EXAMPLE], 'state_swapped.txt')
    print('exit', code)
    for l in lines(err, '[playthrough] CONTINUE', 'labels:', '[save guard]', '[mods] added'):
        print(l[:300])
    check('labels: ' in err and 'was number %d in the save' % a.species in err, 'the log says Zorblat was %d in the save and has another number now' % a.species)
    check('CONTINUE refused' not in err and '[save guard]' not in err, 'not refused, the guard stays quiet')
    check(party2(run_dir, 'state_swapped.txt') == a.species + 1, 'party slot 2 is still Zorblat, now number %d (%s)' % (a.species + 1, party2(run_dir, 'state_swapped.txt')))
    check(card_digest(run_dir) != digest, 'the card holds the remapped numbers')
    backups = os.path.join(run_dir, 'card', 'save_backups')
    check(os.path.isdir(backups) and any(os.walk(backups)), 'a backup of the old file was made first (save_backups)')
    text = setup_text(run_dir)
    check('"label": "species:example.zorblat/zorblat"' in text and '"id": %d' % (a.species + 1) in text, 'the setup file now has the labels and the new numbers')
    digest2 = card_digest(run_dir)

    print('=== 4. back to the first order: remapped back by label')
    code, err = cont('old_continue_back', [EXAMPLE, pad], 'state_back.txt')
    for l in lines(err, '[playthrough] CONTINUE', 'labels:', '[save guard]'):
        print(l[:300])
    check('labels: ' in err and 'CONTINUE refused' not in err and party2(run_dir, 'state_back.txt') == a.species, 'party slot 2 is Zorblat again (%s)' % party2(run_dir, 'state_back.txt'))
    print('=== 5. without the mods: refused (the row is not there), the card is not read or changed')
    digest3 = card_digest(run_dir)
    code, err = cont('old_continue_without', [], 'state_without.txt')
    for l in lines(err, '[playthrough] CONTINUE', '[card] no memory card', '[save guard]'):
        print(l[:400])
    check('CONTINUE refused' in err and 'Zorblat' in err, 'CONTINUE is refused and names the Zorblat row')
    check(card_digest(run_dir) == digest3, 'the card is unchanged')
    return 0 if ok else 1


def do_dex(a):
    """The table rows in the running game (state probes of the PC tables): the example mod's species has its own height, weight and
    Pokedex category/description messages (not Eevee's), its move has the special category, and the Metronome hook is set."""
    run_dir = os.path.abspath(os.path.join(a.out, 'dex'))
    if os.path.isdir(run_dir):
        shutil.rmtree(run_dir)
    os.makedirs(run_dir)
    probes = os.path.join(run_dir, 'probes.txt')
    shutil.copy(os.path.join(REPO, 'tools', 'added_rows_probes.txt'), probes)
    out_file = os.path.join(run_dir, 'state.txt')
    code, err = run_game(a, run_dir, 'dex', [EXAMPLE],
                         ['XD_DETERMINISTIC=1', 'XD_LOG_RNG=0', 'XD_INPUT_SCRIPT=2900:a,3300:exit', 'XD_STATE_PROBES=' + probes.replace(os.sep, '/'),
                          'XD_STATE_FRAMES=3000-3200/100', 'XD_STATE_OUT=' + out_file.replace(os.sep, '/')])
    print('exit', code)
    for l in lines(err, '[mods] added', '[mods] message bank', '[mods] Metronome', 'problem'):
        print(l)
    state = open(out_file).read() if os.path.exists(out_file) else ''
    print(state or 'no state')
    return 0


def do_refuse(a):
    """Steps 3 and 4 of `save` again on the card the last `save` run left (without redoing the New Game)."""
    run_dir = os.path.abspath(os.path.join(a.out, 'save'))
    common = ['XD_DETERMINISTIC=1', 'XD_DEV_MENU=1', 'XD_LOG_RNG=0']
    pt = os.path.join(run_dir, 'card', 'playthroughs')
    for root, _, names in os.walk(pt):
        for n in names:
            if n.endswith('.json.off'):
                os.rename(os.path.join(root, n), os.path.join(root, n[:-4]))
    digest = card_digest(run_dir)
    print('card digest before', digest)
    print('=== 3. CONTINUE without the mod, the save has its setup file: refused before the card is read')
    extra = ['XD_NEWGAME_SCREEN=1'] if a.screen else []
    code, err = run_game(a, run_dir, 'continue_without', [], common + extra + ['XD_INPUT_SCRIPT=%s,6000:exit' % CONTINUE_INPUT])
    print('exit', code)
    for l in lines(err, '[playthrough] CONTINUE', '[playthrough] the save', '[card] no memory card', '[save guard]', 'STUCK', 'crash', 'Stopped'):
        print(l[:900])
    print('card digest', card_digest(run_dir), '(same: %s)' % (card_digest(run_dir) == digest))
    return 0


def do_vanilla(a):
    """Faithful: CONTINUE of a plain library save (no mods, no setup file) with this build and with another build (--main-exe, e.g. main's):
    the RNG lines of both runs must be equal (the save guard, the message bank and the hook wrappers change nothing)."""
    save = os.path.join(os.environ.get('APPDATA', ''), 'Pokemon XD', 'savepoints', a.savepoint, 'Card A')
    results = {}
    for label, exe in (('this', a.exe), ('main', a.main_exe)):
        run_dir = os.path.abspath(os.path.join(a.out, 'vanilla_' + label))
        if os.path.isdir(run_dir):
            shutil.rmtree(run_dir)
        card_a = os.path.join(run_dir, 'card', 'USA', 'Card A')
        os.makedirs(card_a)
        for f in os.listdir(save):
            shutil.copy(os.path.join(save, f), card_a)
        saved = a.exe
        a.exe = exe
        code, err = run_game(a, run_dir, 'continue', [], ['XD_DETERMINISTIC=1', 'XD_DISC_TIMING=fast', 'XD_LOG_RNG=30', 'XD_TURBO=4',
                                                           'XD_INPUT_SCRIPT=%s,6200:exit' % CONTINUE_INPUT])
        a.exe = saved
        rng = [re.sub(r'.*game frame (\d+) .*?: (rng 0x[0-9a-f]+).*', r'\1 \2', l) for l in err.split('\n') if 'rng 0x' in l]
        results[label] = rng
        print(label, 'exit', code, '|', len(rng), 'RNG lines |', ' '.join(lines(err, '[save guard]', 'Stopped')) or 'no guard, no stop')
    n = min(len(results['this']), len(results['main']))
    first = next((i for i in range(n) if results['this'][i] != results['main'][i]), None)
    print('RNG lines: %d (this build) vs %d (other build): first %d compared: %s' %
          (len(results['this']), len(results['main']), n, 'IDENTICAL' if first is None else 'first difference at line %d' % first))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['list', 'battle', 'save', 'refuse', 'vanilla', 'dex', 'labels', 'old', 'dexflags', 'dexown', 'menus', 'cont'])
    ap.add_argument('--old-exe', help='old: an xd.exe from before labels (main\'s build)')
    ap.add_argument('--main-exe', help='vanilla: the other xd.exe (main\'s)')
    ap.add_argument('--savepoint', default='100_Krane_got_kidnapped', help='vanilla: a library save point')
    ap.add_argument('--exe')
    ap.add_argument('--tool')
    ap.add_argument('--out', required=True)
    ap.add_argument('--main-rng', help='the rng.txt of a run of main\'s xd.exe with no mod (script_mod_battle.py)')
    ap.add_argument('--screen', action='store_true', help='refuse: XD_NEWGAME_SCREEN=1 (the port screens on, as in a player Enhanced run)')
    ap.add_argument('--species', type=int, default=415, help='the number the new species got (xd_data_mods --ids)')
    ap.add_argument('--routes', default='party,pda', help='menus: which routes (party, pda, pda_wave)')
    ap.add_argument('--mod-dir', help='another example mod folder instead of add-zorblat (the species mod of tools/species_assets_test.py, made by tools/examples/make_species_assets.py)')
    a = ap.parse_args()
    if a.mod_dir:
        global EXAMPLE
        EXAMPLE = os.path.abspath(a.mod_dir)
    a.exe = os.path.abspath(a.exe) if a.exe else a.exe
    a.tool = os.path.abspath(a.tool) if a.tool else a.tool
    a.out = os.path.abspath(a.out)
    return {'list': do_list, 'battle': do_battle, 'save': do_save, 'refuse': do_refuse, 'vanilla': do_vanilla, 'dex': do_dex, 'labels': do_labels, 'old': do_old, 'dexflags': do_dexflags, 'dexown': do_dexown, 'menus': do_menus, 'cont': do_cont}[a.mode](a)


if __name__ == '__main__':
    sys.exit(main())
