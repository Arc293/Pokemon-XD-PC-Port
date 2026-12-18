"""Story-mod tool for Pokemon XD room scripts (GSscript / Tiga bytecode).

  xdscript.py extract <disc> <outdir>        every room script (+ the common script) as .bin
  xdscript.py decompile <script.bin> <out.xds> [--disc <disc>] [--tool <xd_data_mods.exe>]   (with a disc: message text shown as comments, also next to
                                              the calls that take a message number; with the tool too: item and Pokemon names next to their numbers)
  xdscript.py compile <in.xds> <out.bin>
  (decompile ... --gvar-names: also names for the way the script uses its own variables: `gvarname N NAME` lines and gvar[NAME], guesses each with a "check" meaning; gvarnames.py lists them)
  xdscript.py check <mod folder>              reads the mod's scripts and texts back, says what is wrong
  xdscript.py mod <in.xds>... --out <mod folder> --name <mod id> --disc <disc>   a ready mod (mod.json, fsys/...)
                                              [--lua <folder>] [--objects <folder of <room>.json>]  (people, zones, chests, music, doors of rooms)
                                              [--data <folder of .json>]  (the mod's own data files: new battles, trainers, items... "add" blocks)
  xdscript.py flagnames <disc> --out <file> [--tool <xd_data_mods.exe>]   names for the game's story flags, made from your disc;
                                              then: set XD_FLAG_NAMES=<file>  (or --flag-names <file>) and write `flag game.NAME`
  xdscript.py selftest <disc> [workdir]      extract -> decompile -> compile, bytes must be identical
  xdscript.py edittest <disc> [workdir]      edit one script, compile, parse it back
  xdscript.py flags <script_cmds flags.json> regenerate tools/story/flags.json from the decomp's flags.json

Extracted scripts are game data: write them under build\\ or a scratch folder, never into the repo.
Run with `python -I`; docs/STORY_MODS.md describes the text format."""
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import disc as discmod
import gstext
import tigafmt
import xds


def find_scripts(d):
    """Yield (filename, source, bytes) for every script on the disc."""
    for path in sorted(d.files):
        if not path.endswith('.fsys'):
            continue
        data = d.file(path)
        if data[:4] != b'FSYS':
            continue
        stem = os.path.basename(path)[:-5]
        for k, nm, t, get in discmod.fsys_entries(data):
            if t != 7:
                continue
            fn = stem if nm == stem else '%s__%s' % (stem, nm)
            yield fn, '%s entry %d' % (path, k), get()

    rel = None
    for k, nm, t, get in discmod.fsys_entries(d.file('common.fsys')):
        if nm == 'common_rel':
            rel = get()
    if rel:
        for m in re.finditer(b'TCOD', rel):
            o = m.start()
            if o + 16 > len(rel):
                continue
            size = struct.unpack_from('>I', rel, o + 4)[0]
            if size < 0x100 or o + size > len(rel) or rel[o + 16:o + 20] != b'FTBL':
                continue
            blob = rel[o:o + size]
            try:
                tigafmt.parse_bin(blob)
            except Exception:
                continue
            yield 'common_script', 'common.fsys common_rel +0x%x' % o, blob


def cmd_extract(a):
    d = discmod.Disc(a[0])
    out = a[1]
    os.makedirs(out, exist_ok=True)
    rows = []
    for fn, src, b in find_scripts(d):
        open(os.path.join(out, fn + '.bin'), 'wb').write(b)
        rows.append('%s.bin\t%d\t%s' % (fn, len(b), src))
    open(os.path.join(out, 'manifest.tsv'), 'w').write('file\tsize\tsource\n' + '\n'.join(rows) + '\n')
    print('extracted %d scripts to %s' % (len(rows), out))


def decompile_bytes(b, name, cmds):
    return xds.write_text(tigafmt.parse_bin(b), cmds, name)


def compile_text(text, cmds):
    return tigafmt.build_bin(xds.parse_text(text, cmds))


def split_opts(a, names):
    """(positional args, {--name: value})."""
    pos, opts, i = [], {}, 0
    while i < len(a):
        if a[i] in names:
            if i + 1 >= len(a):
                sys.exit('error: %s needs a value' % a[i])
            opts[a[i]] = a[i + 1]
            i += 2
        elif a[i].startswith('--'):
            sys.exit('error: unknown option %s' % a[i])
        else:
            pos.append(a[i])
            i += 1
    return pos, opts


def archive_of(stem):
    """Archive name (without .fsys) of an extracted script name: `<archive>` or `<archive>__<entry>`."""
    return stem.split('__')[0]


def room_text(d, archive):
    """(entry index, bytes) of the room archive's text bank (type 5), or None."""
    path = archive + '.fsys'
    if path not in d.files:
        raise KeyError(path)
    for k, nm, t, get in discmod.fsys_entries(d.file(path)):
        if t == 5:
            return k, get()
    return None


def script_entry(d, archive, size_hint=None):
    """Index of the archive's script entry (type 7)."""
    for k, nm, t, get in discmod.fsys_entries(d.file(archive + '.fsys')):
        if t == 7:
            return k
    raise KeyError('no script in ' + archive)


def texts_for(d, archive):
    """{message number: text}: the room's own bank and the common one (the room's first, as the game looks them up)."""
    res = dict(gstext.common_bank(d))
    rt = room_text(d, archive)
    if rt:
        res.update(gstext.parse_bank(rt[1]))
    return res


def cmd_decompile(a):
    gv = "--gvar-names" in a
    a = [x for x in a if x != "--gvar-names"]
    pos, opts = split_opts(a, ("--disc", "--tool"))
    cmds = xds.Cmds()
    tool = opts.get('--tool') or os.environ.get('XD_DATA_MODS_TOOL')
    tool = os.path.abspath(tool) if tool else tool
    if tool and os.path.exists(tool) and '--disc' in opts:
        import subprocess
        names = {}
        for lst in ('item', 'species'):
            r = subprocess.run([tool, opts['--disc'], '--names', lst], capture_output=True, text=True)
            names[lst] = {}
            for line in r.stdout.splitlines():
                m = re.match(r'\s*(\d+)\s+(.*?)\s*$', line)
                if m:
                    names[lst].setdefault(int(m.group(1)), m.group(2))
        xds.set_value_names(names)
    b = open(pos[0], 'rb').read()
    name = os.path.splitext(os.path.basename(pos[0]))[0]
    texts = None
    if '--disc' in opts:
        texts = texts_for(discmod.Disc(opts['--disc']), archive_of(name))
        texts = {k: v for k, v in texts.items() if k >= 100}
    open(pos[1], 'w', newline='\n', encoding='utf-8').write(xds.write_text(tigafmt.parse_bin(b), cmds, name, texts, gvar_names=gv))


def cmd_mod(a):
    pos, opts = split_opts(a, ('--out', '--name', '--disc', '--lua', '--objects', '--data'))
    disc_path = opts.get('--disc') or os.environ.get('XD_DISC')
    if not pos or '--out' not in opts or '--name' not in opts or not disc_path:
        sys.exit('usage: xdscript.py mod <in.xds>... --out <mod folder> --name <mod id> --disc <disc> [--lua <folder with the mod\'s .lua files>]')
    mod_id = opts['--name']
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', mod_id):
        sys.exit('error: the mod name may only hold letters, digits, - _ . (it is the mod id)')
    d = discmod.Disc(disc_path)
    cmds = xds.Cmds()
    out = opts['--out']
    done = {}
    flags = {}
    rooms = {}
    floors_used = []
    lua_called = []
    persons = {}
    funcs = {}
    zones_asked = {}
    refs = {'battle': {}, 'item': {}, 'species': {}, 'song': {}}
    for path in pos:
        text = open(path, encoding='utf-8').read()
        m = re.search(r'^script\s+(\S+)', text, re.M)
        if not m:
            sys.exit('error: %s: no "script <name>" line (the room the script belongs to, e.g. script D1_labo_B1)' % path)
        stem = m.group(1)
        arc = 'common_script' if stem == 'common_script' else archive_of(stem)
        if arc != 'common_script' and arc + '.fsys' not in d.files:
            sys.exit('error: %s: the disc has no room archive %s.fsys (check the "script" line)' % (path, arc))
        try:
            s = xds.parse_text(text, cmds)
            blob = tigafmt.build_bin(s)
        except tigafmt.FormatError as e:
            sys.exit('error: %s: %s' % (path, e))
        key = ('room:' + s.newroom) if s.newroom else arc
        if key in done:
            sys.exit('error: %s and %s are both for %s: one mod changes a room once' % (done[key], path, s.newroom or arc))
        done[key] = path
        persons[key.replace('room:', '')] = dict(s.persons)
        funcs[key.replace('room:', '')] = [it[1] for it in s.items if it[0] == 'func']
        zones_asked[key.replace('room:', '')] = list(s.zones)
        for nm, bits in s.flags.items():
            flags[nm] = max(bits, flags.get(nm, 1))
        floors_used.extend(f for f in s.floors if f not in floors_used)
        for kind in refs:
            for nm in getattr(s, 'refs_' + kind):
                refs[kind].setdefault(nm, path)
        lua_called.extend(n for n in s.lua_calls if n not in lua_called)
        if arc == 'common_script':
            if s.newroom or s.texts:
                sys.exit('error: %s: the common script cannot be a new room and has no words of its own (text @name lines belong to a room script)' % path)
            folder = os.path.join(out, 'common_script')
            os.makedirs(folder, exist_ok=True)
            open(os.path.join(folder, 'common_script.bin'), 'wb').write(blob)
            print('%s -> common_script/common_script.bin (%d bytes)' % (path, len(blob)))
            continue
        if s.newroom:
            rooms[s.newroom] = arc
            where = 'rooms/%s' % s.newroom
            folder = os.path.join(out, 'rooms', s.newroom)
        else:
            where = 'fsys/%s.fsys' % arc
            folder = os.path.join(out, 'fsys', arc + '.fsys')
        os.makedirs(folder, exist_ok=True)
        k = script_entry(d, arc)
        open(os.path.join(folder, '#%d.bin' % k), 'wb').write(blob)
        print('%s -> %s/#%d.bin (%d bytes)' % (path, where, k, len(blob)))
        if s.texts and room_text(d, arc) is None:


            if len(s.texts) > gstext.TEXT_LIMIT - gstext.TEXT_BASE:
                sys.exit('error: too many new texts')
            os.makedirs(os.path.join(out, 'texts'), exist_ok=True)
            room_name = s.newroom or arc
            doc = {'texts': {str(gstext.TEXT_BASE + i): t[1] for i, t in enumerate(s.texts)}}
            with open(os.path.join(out, 'texts', room_name + '.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(doc, f, indent=2, ensure_ascii=False)
                f.write('\n')
            print('%d new text(s) (message numbers %d..%d) -> texts/%s.json (room %s has no text bank: the game adds one when mods load)' % (
                len(s.texts), gstext.TEXT_BASE, gstext.TEXT_BASE + len(s.texts) - 1, room_name, arc))
        elif s.texts:
            rt = room_text(d, arc)
            if len(s.texts) > gstext.TEXT_LIMIT - gstext.TEXT_BASE:
                sys.exit('error: too many new texts')
            bank = gstext.add_texts(rt[1], [(gstext.TEXT_BASE + i, t[1]) for i, t in enumerate(s.texts)])
            open(os.path.join(folder, '#%d.bin' % rt[0]), 'wb').write(bank)
            print('%d new text(s) (message numbers %d..%d) -> %s/#%d.bin (%d bytes, was %d)' % (
                len(s.texts), gstext.TEXT_BASE, gstext.TEXT_BASE + len(s.texts) - 1, where, rt[0], len(bank), len(rt[1])))
    objects = {}
    if '--objects' in opts:
        import objects_check
        src = opts['--objects']
        for fn in sorted(os.listdir(src)):
            if not fn.lower().endswith('.json'):
                continue
            room = fn[:-5]
            doc, problems = objects_check.load(os.path.join(src, fn), persons.get(room), funcs.get(room), zones_asked.get(room))
            if problems:
                sys.exit('error: %s: %s' % (fn, '; '.join(problems)))
            objects[room] = doc
            for nm in objects_check.flags_of(doc):
                flags.setdefault(nm, 1)
        os.makedirs(os.path.join(out, 'objects'), exist_ok=True)
        for room, doc in objects.items():
            with open(os.path.join(out, 'objects', room + '.json'), 'w', encoding='utf-8', newline='\n') as f:
                json.dump(doc, f, indent=2)
                f.write('\n')
            print('objects of %s -> objects/%s.json (%s)' % (room, room, objects_check.summary(doc)))
    if '--data' in opts:
        import shutil
        src = opts['--data']
        data_files = sorted(f for f in os.listdir(src) if f.lower().endswith('.json'))
        if not data_files:
            sys.exit('error: --data %s has no .json files' % src)
        os.makedirs(os.path.join(out, 'data'), exist_ok=True)
        for fn in data_files:
            try:
                json.load(open(os.path.join(src, fn), encoding='utf-8'))
            except ValueError as e:
                sys.exit('error: --data %s: %s is not valid JSON: %s' % (src, fn, e))
            shutil.copyfile(os.path.join(src, fn), os.path.join(out, 'data', fn))
        print('%d data file(s) -> data/' % len(data_files))
    declared = data_rows(os.path.join(out, 'data'))
    for kind, label in (('battle', 'battles'), ('item', 'items'), ('species', 'pokemon')):
        for nm, where in sorted(refs[kind].items()):
            if nm not in declared[kind]:
                print('warning: %s: `%s @%s` names a %s row that no data file of this mod adds (data/*.json "add": {"%s": {"%s": ...}}); '
                      'another mod\'s row? then that mod must be on' % (os.path.basename(where), kind, nm, kind, label, nm))
    if flags:
        seen = {}
        for nm in flags:
            ph = tigafmt.flag_placeholder(nm)
            if ph in seen:
                sys.exit('error: the flags %s and %s get the same stand-in number; rename one' % (seen[ph], nm))
            seen[ph] = nm
        os.makedirs(os.path.join(out, 'data'), exist_ok=True)
        rows = {nm: ({'bits': bits} if bits != 1 else {}) for nm, bits in sorted(flags.items())}
        with open(os.path.join(out, 'data', 'story_flags.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'add': {'flags': rows}}, f, indent=2)
            f.write('\n')
        print('%d story flag(s) (%s) -> data/story_flags.json; the game gives them their ids when mods load' % (len(flags), ', '.join(sorted(flags))))
    if rooms:
        seen = {}
        for nm in rooms:
            ph = tigafmt.floor_placeholder(nm)
            if ph in seen:
                sys.exit('error: the rooms %s and %s get the same stand-in number; rename one' % (seen[ph], nm))
            seen[ph] = nm
        os.makedirs(os.path.join(out, 'data'), exist_ok=True)
        with open(os.path.join(out, 'data', 'story_rooms.json'), 'w', encoding='utf-8', newline='\n') as f:
            json.dump({'add': {'floors': {nm: {'copy': arc} for nm, arc in sorted(rooms.items())}}}, f, indent=2)
            f.write('\n')
        print('%d new room(s) (%s) -> data/story_rooms.json; the game gives them their floor numbers when mods load' % (
            len(rooms), ', '.join('%s = a copy of %s' % kv for kv in sorted(rooms.items()))))
    for nm in floors_used:
        if nm not in rooms:
            print('note: `floor @%s` names a room this mod does not add (a room of another mod? then that mod must be on)' % nm)
    meta = {'id': mod_id, 'name': mod_id, 'version': '1.0', 'author': '', 'game': 'GXXE01',
            'description': 'Story mod made with tools/story/xdscript.py: ' + ', '.join(sorted(done)) + '.',
            'applies': 'new_playthrough'}
    if '--lua' in opts:
        import shutil
        src = opts['--lua']
        lua_files = sorted(f for f in os.listdir(src) if f.lower().endswith(('.lua', '.luau')))
        if not lua_files:
            sys.exit('error: --lua %s has no .lua files' % src)
        os.makedirs(os.path.join(out, 'scripts'), exist_ok=True)
        for fn in lua_files:
            shutil.copyfile(os.path.join(src, fn), os.path.join(out, 'scripts', fn))
        meta['scripts'] = True
        print('%d Lua file(s) -> scripts/ (mod.json "scripts": true)' % len(lua_files))
    missing = lua_functions_missing(out, lua_called)
    for nm in missing:
        print('warning: a script calls `lua "%s"`, but no scripts/*.lua of this mod has story_function("%s", ...)' % (nm, nm))
    with open(os.path.join(out, 'mod.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(meta, f, indent=2)
        f.write('\n')
    print('mod %s written to %s' % (mod_id, out))


def data_rows(ddir):
    """The rows the mod's data files add, by kind: {'battle': {names}, 'item': {...}, 'species': {...}}."""
    tables = {'battle': ('battles', 'fight_encount_data'), 'item': ('items', 'item_data_prime'), 'species': ('pokemon', 'pokemon_data')}
    out = {k: set() for k in tables}
    for fn in sorted(os.listdir(ddir)) if os.path.isdir(ddir) else []:
        if not fn.lower().endswith('.json'):
            continue
        try:
            add = json.load(open(os.path.join(ddir, fn), encoding='utf-8')).get('add', {})
        except (ValueError, AttributeError):
            continue
        for kind, names in tables.items():
            for t in names:
                if isinstance(add.get(t), dict):
                    out[kind].update(add[t])
    return out


def lua_functions_missing(mod_folder, names):
    """The `lua "name"` calls of a mod's scripts that no scripts/*.lua of the mod registers with story_function("name", ...)."""
    have = set()
    sdir = os.path.join(mod_folder, 'scripts')
    for fn in sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []:
        if fn.lower().endswith(('.lua', '.luau')):
            have.update(re.findall(r'story_function\(\s*["\']([^"\']+)["\']', open(os.path.join(sdir, fn), encoding='utf-8', errors='replace').read()))
    return [n for n in names if n not in have]


def cmd_compile(a):
    cmds = xds.Cmds()
    text = open(a[0], encoding='utf-8').read()
    try:
        out = compile_text(text, cmds)
    except tigafmt.FormatError as e:
        sys.exit('error: %s' % e)
    open(a[1], 'wb').write(out)
    print('wrote %s (%d bytes)' % (a[1], len(out)))


def cmd_check(a):
    """Check the script and text entries of a mod folder (what the game itself does not report)."""
    pos, opts = split_opts(a, ('--disc',))
    disc_path = opts.get('--disc') or os.environ.get('XD_DISC')
    if len(pos) != 1:
        sys.exit('usage: xdscript.py check <mod folder> [--disc <disc>]')
    cmds = xds.Cmds()
    root = os.path.join(pos[0], 'fsys')
    bad = checked = 0
    declared_rooms = {}
    lua_names = []
    declared = {}
    ddir = os.path.join(pos[0], 'data')
    for fn in sorted(os.listdir(ddir)) if os.path.isdir(ddir) else []:
        if fn.lower().endswith('.json'):
            try:
                doc = json.load(open(os.path.join(ddir, fn), encoding='utf-8')).get('add', {})
                for nm in doc.get('flags', {}):
                    declared[tigafmt.flag_placeholder(nm)] = nm
                for nm in doc.get('floors', {}):
                    declared_rooms[tigafmt.floor_placeholder(nm)] = nm
            except (ValueError, AttributeError):
                pass
    rows_declared = data_rows(ddir)
    stand_ins = {'battle': (tigafmt.BATTLE_MARK, {tigafmt.battle_placeholder(n): n for n in rows_declared['battle']}),
                 'item': (tigafmt.ITEM_MARK, {tigafmt.item_placeholder(n): n for n in rows_declared['item']}),
                 'species': (tigafmt.SPECIES_MARK, {tigafmt.species_placeholder(n): n for n in rows_declared['species']})}
    if declared:
        print('story flags declared: %s' % ', '.join(sorted(declared.values())))
    if declared_rooms:
        print('rooms declared: %s' % ', '.join(sorted(declared_rooms.values())))
    rdir = os.path.join(pos[0], 'rooms')
    folders = [(os.path.join(root, arc), arc) for arc in (sorted(os.listdir(root)) if os.path.isdir(root) else [])]
    for rn in (sorted(os.listdir(rdir)) if os.path.isdir(rdir) else []):
        if rn not in declared_rooms.values():
            print('warning: rooms/%s: no data file of this mod adds a room of that name (data/*.json "add": {"floors": ...})' % rn)
        folders.append((os.path.join(rdir, rn), 'rooms/' + rn))
    if os.path.isdir(os.path.join(pos[0], 'common_script')):
        folders.append((os.path.join(pos[0], 'common_script'), 'common_script'))
    for fold, arc in folders:
        for fn in sorted(os.listdir(fold)):
            path = os.path.join(fold, fn)
            b = open(path, 'rb').read()
            checked += 1
            label = '%s/%s' % (arc, fn)
            if b[:4] == b'TCOD':
                try:
                    s = tigafmt.parse_bin(b)
                    again = tigafmt.build_bin(xds.parse_text(xds.write_text(s, cmds, 'check'), cmds))
                    for it in s.items:
                        if it[0] == 'op' and it[1] == 'method' and (it[2][0], it[2][1]) not in cmds.meth:
                            print('warning: %s: method %s.m0x%x is not a command the tool knows' % (
                                label, cmds.cname(it[2][0]), it[2][1]))
                    for it in s.items:
                        if it[0] == 'op' and it[1] == 'push.int' and (it[2][0] & 0xFF000000) == tigafmt.FLAG_MARK and it[2][0] not in declared:
                            print('warning: %s: a story flag number (%#x) that no data file of this mod declares' % (label, it[2][0]))
                    for it in s.items:
                        if it[0] == 'op' and it[1] == 'push.int' and (it[2][0] & 0xFF000000) == tigafmt.FLOOR_MARK and it[2][0] not in declared_rooms:
                            print('warning: %s: a room number (%#x) of a room that no data file of this mod adds (another mod\'s room?)' % (label, it[2][0]))
                    for it in s.items:
                        if it[0] == 'op' and it[1] == 'push.int':
                            for kind, (mark, known) in stand_ins.items():
                                if (it[2][0] & 0xFF000000) == mark and it[2][0] not in known:
                                    print('warning: %s: a %s of the mod (%#x) that no data file of this mod adds (another mod\'s row?)' % (label, kind, it[2][0]))
                    for n, it in enumerate(s.items):
                        if it[0] == 'op' and it[1] == 'method' and (it[2][0], it[2][1]) == (0, 0x100):
                            prev = [x for x in s.items[max(0, n - 6):n] if x[0] == 'op' and x[1] == 'push.str']
                            if prev and not str(prev[-1][2][0]).startswith(('zone:', "b'zone:")):
                                lua_names.append(prev[-1][2][0].decode('utf-8', 'replace') if isinstance(prev[-1][2][0], bytes) else prev[-1][2][0])
                    if again != b:
                        print('warning: %s: reads as a script but does not rebuild to the same bytes' % label)
                    print('ok: %s: script, %d bytes' % (label, len(b)))
                except Exception as e:
                    bad += 1
                    print('BAD: %s: not a readable script: %s' % (label, e))
            elif fn.startswith('#') and len(b) >= 0x10 and b[:2] == b'\x00\x00':
                try:
                    gstext.parse_bank(b)
                    print('ok: %s: text bank, %d bytes' % (label, len(b)))
                except Exception as e:
                    bad += 1
                    print('BAD: %s: not a readable text bank: %s' % (label, e))
            else:
                bad += 1
                print('BAD: %s: neither a script (TCOD) nor a text bank; the game switches this file off and keeps its own script' % label)
    tdir = os.path.join(pos[0], 'texts')
    for fn in sorted(os.listdir(tdir)) if os.path.isdir(tdir) else []:
        checked += 1
        try:
            tx = json.load(open(os.path.join(tdir, fn), encoding='utf-8'))['texts']
            for k, v in tx.items():
                if not (k.isdigit() and gstext.TEXT_BASE <= int(k) <= 0xFFFFF):
                    raise ValueError('the text number %s must be %d or more' % (k, gstext.TEXT_BASE))
                gstext.encode(v)
            print('ok: texts/%s: %d message(s) for a room with no text bank' % (fn, len(tx)))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            bad += 1
            print('BAD: texts/%s: %s' % (fn, e))
    odir = os.path.join(pos[0], 'objects')
    for fn in sorted(os.listdir(odir)) if os.path.isdir(odir) else []:
        import objects_check
        doc, problems = objects_check.load(os.path.join(odir, fn), False, None, None)
        if fn.lower().endswith('.json') and not problems:
            print('ok: objects/%s: %s' % (fn, objects_check.summary(doc)))
            if fn[:-5] not in declared_rooms.values() and not os.path.isdir(os.path.join(root, fn[:-5] + '.fsys')):
                print('note: objects/%s is for a room of the disc or of another mod (it is looked up by name when the mods load)' % fn)
        else:
            bad += 1
            for pr in problems or ['not a .json file']:
                print('BAD: objects/%s: %s' % (fn, pr))
    for nm in lua_functions_missing(pos[0], lua_names):
        print('warning: a script calls the Lua function "%s", but no scripts/*.lua of this mod has story_function("%s", ...)' % (nm, nm))
    print('%d file(s) checked, %d bad' % (checked, bad))
    sys.exit(1 if bad else 0)


def cmd_selftest(a):
    d = discmod.Disc(a[0])
    work = a[1] if len(a) > 1 else None
    cmds = xds.Cmds()
    n = ident = raw = 0
    bad = []
    unk_methods = {}
    for fn, src, b in find_scripts(d):
        n += 1
        try:
            s = tigafmt.parse_bin(b)
            text = xds.write_text(s, cmds, fn)
            out = compile_text(text, cmds)
            raw += sum(1 for it in s.items if it[0] == 'op' and it[1] == '.word')
            for it in s.items:
                if it[0] == 'op' and it[1] == 'method' and (it[2][0], it[2][1]) not in cmds.meth:
                    unk_methods[(it[2][0], it[2][1])] = unk_methods.get((it[2][0], it[2][1]), 0) + 1
            if out == b:
                ident += 1
            else:
                bad.append((fn, 'bytes differ (%d vs %d)' % (len(b), len(out))))
            if work:
                os.makedirs(work, exist_ok=True)
                open(os.path.join(work, fn + '.xds'), 'w', newline='\n').write(text)
        except Exception as e:
            bad.append((fn, repr(e)))
    print('scripts: %d  byte-identical after extract -> decompile -> compile: %d  differ: %d' % (n, ident, len(bad)))
    print('raw .word fallbacks: %d' % raw)
    for fn, why in bad[:20]:
        print('  DIFF', fn, why)
    if unk_methods:
        print('methods used by scripts but unknown to commands.json (class,method): count')
        for (c, m), k in sorted(unk_methods.items()):
            print('  %s.m0x%x  x%d' % (cmds.cname(c), m, k))
    sys.exit(1 if bad else 0)


def cmd_edittest(a):
    """Edit a copy of one room's script: change a flag number and a string, add a function, compile, parse back."""
    d = discmod.Disc(a[0])
    work = a[1] if len(a) > 1 else os.path.join('edittest_work')
    os.makedirs(work, exist_ok=True)
    cmds = xds.Cmds()
    pick = None
    for fn, src, b in find_scripts(d):
        text = xds.write_text(tigafmt.parse_bin(b), cmds, fn)
        if 'push.str' in text and re.search(r'method G\.\w+\s*;.*flag \d+', text):
            pick = (fn, b, text)
            break
    if not pick:
        sys.exit('no suitable script found')
    fn, orig, text = pick
    m = re.search(r'push\.int (\d+)\n(\s+)method G\.\w+\s*;.*flag (\d+)', text)
    new = text
    if m:
        new = new.replace(m.group(0), m.group(0).replace('push.int %s' % m.group(1), 'push.int 12345', 1), 1)
    sm = re.search(r'push\.str "([^"]*)"', new)
    new = new.replace(sm.group(0), 'push.str "EDITED %s"' % sm.group(1), 1)
    new += '\nfunc my_new_function\n    push.str "a brand new string"\n    method G.printf\n    return\n'
    open(os.path.join(work, fn + '.edited.xds'), 'w', newline='\n').write(new)
    out = compile_text(new, cmds)
    open(os.path.join(work, fn + '.edited.bin'), 'wb').write(out)
    s2 = tigafmt.parse_bin(out)
    text2 = xds.write_text(s2, cmds, fn)
    again = compile_text(text2, cmds)
    names = [it[1] for it in s2.items if it[0] == 'func']
    ok = again == out and 'my_new_function' in names and b'EDITED' in out and b'a brand new string' in out
    print('script %s: original %d bytes -> edited %d bytes; functions %d -> %d' % (
        fn, len(orig), len(out), sum(1 for it in tigafmt.parse_bin(orig).items if it[0] == 'func'), len(names)))
    print('edit: flag push %s -> 12345; first string prefixed; new function my_new_function added' % (m.group(1) if m else 'none'))
    print('edited script parses back and recompiles identically:', ok)
    sys.exit(0 if ok else 1)


def cmd_flagnames(a):
    """flagnames <disc> --out <file> [--tool <xd_data_mods.exe>]: the names of the game's story flags for `flag game.NAME` in .xds files,
    made from the player's disc (the code's names, the Strategy Memo / chest / door names, and the auto-made ones from the room scripts)."""
    import flagnames
    pos, opts = split_opts(a, ('--out', '--tool'))
    if not pos or '--out' not in opts:
        sys.exit('usage: xdscript.py flagnames <disc> --out <file> [--tool <xd_data_mods.exe: the game own list of table names>]')
    named, lines = {}, []
    tool = opts.get('--tool') or os.environ.get('XD_DATA_MODS_TOOL')
    tool = os.path.abspath(tool) if tool else tool
    if tool and os.path.exists(tool):
        import subprocess
        for lst in ('flag', 'flag_auto'):
            r = subprocess.run([tool, pos[0], '--names', lst], capture_output=True, text=True)
            for line in r.stdout.splitlines():
                m = re.match(r'\s*(\d+)\s+(.*?)(?:    \(check: (.*)\))?$', line)
                if m:
                    ident = re.sub(r'[^A-Za-z0-9]+', '_', m.group(2)).strip('_').upper()
                    named.setdefault(int(m.group(1)), set()).add(ident)
                    lines.append((int(m.group(1)), ident, ('check: ' + m.group(3)) if m.group(3) else ''))
    else:
        print('note: no xd_data_mods tool given: only the names the scripts give (and the code names) are made; the Strategy Memo / chest / door names are missing', file=sys.stderr)
        code = xds.game_flag_names()[1]
        rows = flagnames.autoname(flagnames.scan_disc(pos[0]), set(code), {})
        lines = [(n, name, 'check: ' + m) for n, name, m in rows]
    seen = set()
    with open(opts['--out'], 'w', encoding='utf-8', newline='\n') as f:
        f.write('# Names for story flags made from your disc (xdscript.py flagnames). Auto-made names are GUESSES: read the meaning (check:).\n')
        for n, name, note in sorted(lines):
            if name in seen:
                continue
            seen.add(name)
            f.write('%d  %s  %s\n' % (n, name, note))
    print('%d flag names written' % len(seen))


def cmd_flags(a):
    j = json.load(open(a[0]))['flags']
    out = {k: v['meaning'] for k, v in j.items() if v.get('meaning')}
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'flags.json'), 'w'), indent=1)
    print('flags with a meaning:', len(out))


def main():
    cmds = {'extract': (cmd_extract, 2), 'decompile': (cmd_decompile, 2), 'compile': (cmd_compile, 2), 'mod': (cmd_mod, 1), 'check': (cmd_check, 1),
            'selftest': (cmd_selftest, 1), 'flagnames': (cmd_flagnames, 1), 'edittest': (cmd_edittest, 1), 'flags': (cmd_flags, 1)}
    if '--flag-names' in sys.argv:
        i = sys.argv.index('--flag-names')
        if i + 1 >= len(sys.argv):
            sys.exit('error: --flag-names needs a file')
        xds.use_flag_names_file(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    if len(sys.argv) < 2 or sys.argv[1] not in cmds or len(sys.argv) - 2 < cmds[sys.argv[1]][1]:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]][0](sys.argv[2:])


if __name__ == '__main__':
    main()
