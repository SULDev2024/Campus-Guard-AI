"""Create stage-local copies of the existing browser regressions; never overwrite prior evidence."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'data/stage8_4'
for name in ['verify-stage8-3','verify-stage8-3-flows','verify-stage8-3-isolation','verify-stage8-3-confirmation','verify-stage8-3-recovery','verify-stage8-3-final-states']:
    text=(ROOT/'frontend'/f'{name}.mjs').read_text(encoding='utf-8')
    text=text.replace('8020','8021').replace('5180','5182').replace('stage8_3','stage8_4').replace('stage8.3','stage8.4')
    (ROOT/'frontend'/f'{name.replace("8-3","8-4")}.mjs').write_text(text,encoding='utf-8')
text=(ROOT/'frontend/measure-stage8-3.mjs').read_text(encoding='utf-8').replace('8020','8021').replace('5180','5182').replace('stage8_3','stage8_4').replace('stage8.3','stage8.4')
(ROOT/'frontend/measure-stage8-4.mjs').write_text(text,encoding='utf-8')
baseline=json.loads((ROOT/'data/stage8_3/scientific-artifact-hashes.json').read_text())
bad=[p for p,h in baseline.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
assert not bad,bad
(out/'scientific-preservation.json').write_text(json.dumps({'count':len(baseline),'mismatches':bad},indent=2))
print('Prepared release checks; scientific files unchanged:',len(baseline))
