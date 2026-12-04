"""Check curated documentation, preserved scientific hashes and SVG XML using stdlib."""
from pathlib import Path
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
errors = []
building_path = ROOT / 'frontend/src/data/building.json'
if not building_path.is_file():
    errors.append('Required canonical building model is missing')
dataset = ROOT / 'backend/evaluation/assistant_dataset.json'
expected_dataset_hash = dataset.with_suffix('.sha256').read_text().strip()
if hashlib.sha256(dataset.read_bytes()).hexdigest() != expected_dataset_hash:
    errors.append('Frozen assistant dataset hash mismatch')
manifest = json.loads((ROOT / 'docs/evidence/scientific-artifact-hashes.json').read_text())
for name, expected in manifest.items():
    path = ROOT / name.replace('\\', '/')
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected.lower():
        errors.append('Scientific artifact mismatch: ' + name)

documents = [ROOT / name for name in ['README.md', 'CONTRIBUTING.md', 'SECURITY.md', 'CHANGELOG.md']]
documents += list((ROOT / 'docs').rglob('*.md'))
link_count = 0
for path in documents:
    text = path.read_text(encoding='utf-8')
    # Count explicit Markdown and HTML image links; ignore code examples and external URLs.
    targets = re.findall(r'!?\[[^\]]*\]\(([^\s)]+)(?:\s+[^)]*)?\)', text)
    targets += re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', text)
    for target in targets:
        if target.startswith(('https:', 'http:', 'mailto:')):
            continue
        filename, _, anchor = unquote(target).partition('#')
        dest = (path.parent / filename).resolve() if filename else path
        link_count += 1
        if not dest.is_file():
            errors.append(f'Missing link: {path.relative_to(ROOT)} -> {target}')
            continue
        if anchor and dest.suffix == '.md':
            headings = re.findall(r'^#+\s+(.+?)\s*#*$', dest.read_text(encoding='utf-8'), re.M)
            slugs = {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings}
            if anchor not in slugs:
                errors.append(f'Missing heading: {path.relative_to(ROOT)} -> {target}')

for path in (ROOT / 'docs').rglob('*.svg'):
    try:
        ET.parse(path)
    except ET.ParseError as error:
        errors.append(f'Invalid SVG {path}: {error}')

print(f'Checked {len(manifest)} scientific hashes, {len(documents)} curated documents and {link_count} local links.')
print('Historical stage reports retain references to local-only evidence; these are outside the curated guide link check.')
for error in errors:
    print(error)
sys.exit(bool(errors))
