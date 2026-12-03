#!/usr/bin/env python3
"""Tjekker at alle skills holder de grænser, agenterne stiller. Kun standardbibliotek."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors = []

for skill in sorted(p for p in (ROOT / 'skills').iterdir() if p.is_dir()):
    def fail(msg):
        errors.append(f'{skill.name}: {msg}')

    entry = skill / 'SKILL.md'
    if not entry.is_file():
        fail('mangler SKILL.md')
        continue
    text = entry.read_text(encoding='utf-8')
    m = re.match(r'---\n(.*?)\n---\n', text, re.S)
    if not m:
        fail('mangler frontmatter')
        continue
    fields = {}
    for line in m.group(1).splitlines():
        f = re.match(r'([a-z-]+):\s*(.*)$', line)
        if f:
            v = f.group(2).strip()
            fields[f.group(1)] = json.loads(v) if v.startswith('"') else v
    name = fields.get('name', '')
    if name != skill.name:
        fail(f'name "{name}" matcher ikke mappenavnet')
    if len(name) > 64 or not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', name):
        fail('name må kun have små bogstaver, tal og enkelte bindestreger (maks. 64)')
    if not 0 < len(fields.get('description', '')) <= 1024:
        fail('description skal være 1-1024 tegn')
    if len(fields.get('compatibility', '')) > 500:
        fail('compatibility må højst være 500 tegn')
    if not fields.get('license'):
        fail('mangler license')
    if len(text.splitlines()) > 500:
        fail('SKILL.md er over 500 linjer; flyt indhold til references/ eller scripts/')
    files = [p for p in skill.rglob('*') if p.is_file()
             and p.name != '.DS_Store' and '__pycache__' not in p.parts]
    if len(files) > 100:
        fail('over 100 filer (grænsen i Gemini)')

for name in ('plugin.json', 'marketplace.json'):
    try:
        json.loads((ROOT / '.claude-plugin' / name).read_text(encoding='utf-8'))
    except (OSError, ValueError) as e:
        errors.append(f'.claude-plugin/{name}: {e}')

print('\n'.join(errors) if errors else 'Alle skills er i orden.')
sys.exit(1 if errors else 0)
