"""Run with python test_mod_tidy.py <xd_mod_tidy>. All inputs are synthetic."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(sys.argv.pop(1)).resolve()


class ModTidy(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / 'my mod'
        for folder in ['data/sub', 'scripts', 'battle']:
            (self.root / folder).mkdir(parents=True)
        self.write('mod.json', '{}\n')

    def write(self, name, body):
        path = self.root / name
        path.write_bytes(body.encode())
        return path

    def check(self, expected, *args):
        result = subprocess.run([TOOL, self.root, *args], text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_syntax(self):
        cases = [
            ('["one" "two"]', 8, 'comma is missing'),
            ('[1,,2]', 4, 'extra comma'),
            ('[1,\n]', 3, 'trailing comma'),
            ('{"x": "open', 7, 'closing quote'),
            ('{"x": [1}', 9, "closing ']'"),
            ('{"x":1', 7, "closing '}'"),
            (r'{"x":0,"\u0078":1}', 8, 'appears twice'),
            ('[02]', 3, 'leading zero'),
            ('{"a" 1}', 6, 'colon is missing'),
            ('[1e+]', 5, 'digit is missing'),
            ('truefalse', 5, 'unexpected text'),
        ]
        for i, (bad, _, _) in enumerate(cases):
            self.write(f'data/sub/{i}.json', '\n' + bad)
        script = self.write('scripts/bad.luau', 'local a = 3\nlocal = 4\n')
        output = self.check(1, '--fix')
        for i, (bad, col, reason) in enumerate(cases):
            self.assertIn(f'data/sub/{i}.json line 2 column {col}:', output)
            self.assertIn(reason, output)
            self.assertEqual((self.root / f'data/sub/{i}.json').read_bytes(), ('\n' + bad).encode())
        self.assertRegex(output, r'scripts/bad\.luau line 2 column \d+: Luau:')
        self.assertEqual(script.read_bytes(), b'local a = 3\nlocal = 4\n')
        self.assertFalse(list(self.root.rglob('*.bak*')))

    def test_layout(self):
        self.write('scripts/ok.luau', 'error("must never run")')
        self.write('scripts/ignored.json', '[1,]')
        self.write('other.json', '[1,]')
        source = r'{"z":[-0,1.20e+05,"\u0041\""],"a":{"z":null},"b":true}'
        path = self.write('battle/rules.json', source)
        backup = self.write('battle/rules.json.bak', 'older')
        self.assertEqual(self.check(0), '')
        self.assertEqual(path.read_bytes(), source.encode())
        self.assertEqual(self.check(0, '--fix'), 'Tidy: battle/rules.json\n')
        self.assertEqual(backup.read_bytes(), b'older')
        self.assertEqual((self.root / 'battle/rules.json.bak.1').read_bytes(), source.encode())
        self.assertEqual(path.read_bytes(), br'''{
  "z": [
    -0,
    1.20e+05,
    "\u0041\""
  ],
  "a": {
    "z": null
  },
  "b": true
}
''')
        self.assertEqual(self.check(0, '--fix'), '')
        self.assertEqual(len(list(self.root.rglob('*.bak*'))), 2)

    def test_game_folder_and_recovery(self):
        (self.root / 'games/xg/data').mkdir(parents=True)
        broken = self.write('games/xg/data/values.JSON', '[0 1,,2,]')
        valid = self.write('data/sub/good.json', '{"valid":true}')
        out = self.check(1, '--fix')
        self.assertEqual(out.count('games/xg/data/values.JSON line 1 column '), 3)
        self.assertEqual(broken.read_bytes(), b'[0 1,,2,]')
        self.assertEqual(valid.read_bytes(), b'{\n  "valid": true\n}\n')

    def test_write_failure(self):
        source = self.write('mod.json', '{"id":1}')
        reserved = self.write('mod.json.bak.tmp', 'never overwrite')
        self.check(2, '--fix')
        self.assertEqual(reserved.read_bytes(), b'never overwrite')
        self.assertEqual(source.read_bytes(), b'{"id":1}')

    def test_io(self):
        self.check(2, '--oops')
        (self.root / 'mod.json').unlink()
        self.check(2)


if __name__ == '__main__':
    unittest.main()
