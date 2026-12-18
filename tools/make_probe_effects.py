"""Makes the probe mods: every effect in a range gets its own tone (a made-up sine, never game data), so a run's sound shows which effect played."""
import json, math, os, struct, sys, wave

out = sys.argv[1]
first, last = int(sys.argv[2]), int(sys.argv[3])
mod_id = sys.argv[4] if len(sys.argv) > 4 else 'sfx-probe'
bank = sys.argv[5] if len(sys.argv) > 5 else None
STEP = int(sys.argv[6]) if len(sys.argv) > 6 else 37
BASE = int(sys.argv[7]) if len(sys.argv) > 7 else 300
os.makedirs(os.path.join(out, 'sounds'), exist_ok=True)
effects = []
for fx in range(first, last + 1):
    f = BASE + STEP * (fx - first)
    r = 22050
    n = int(r * 0.12)
    p = os.path.join(out, 'sounds', 'tone_fx%d.wav' % fx)
    w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(r)
    w.writeframes(b''.join(struct.pack('<h', int(12000 * math.sin(2 * math.pi * f * i / r) * min(1, (n - i) / 400))) for i in range(n)))
    w.close()
    e = {'fx': fx, 'file': 'sounds/tone_fx%d.wav' % fx}
    if bank:
        e['bank'] = bank
    effects.append(e)
json.dump({'effects': effects}, open(os.path.join(out, 'sounds', 'effects.json'), 'w'), indent=1)
json.dump({'id': mod_id, 'name': 'Sound probe', 'version': '1.0.0', 'author': 'test', 'description': 'A tone for each effect (made-up sound).',
           'game': 'GXXE01', 'applies': 'restart'}, open(os.path.join(out, 'mod.json'), 'w'), indent=1)
print('made', len(effects), 'effects in', out)
