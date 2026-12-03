#!/usr/bin/env python3
"""Bygger upload-klare zip-filer i dist/. Kun standardbibliotek.

<skill>.zip         skill-mappen øverst (Claude, ChatGPT, Copilot m.fl.)
<skill>-gemini.zip  SKILL.md i roden af zip-filen (Gemini i browseren)

Skills, der kræver MCP, får ingen Gemini-zip, for Gemini i browseren har ikke MCP.
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
SKIP_NAMES = {'.DS_Store'}
NEEDS_MCP = {'overskrift-soegeprofil-audit'}
SKIP_DIRS = {'__pycache__', '__MACOSX', 'node_modules'}


def skill_files(skill):
    for p in sorted(skill.rglob('*')):
        rel = p.relative_to(skill)
        if p.is_file() and p.name not in SKIP_NAMES and not SKIP_DIRS.intersection(rel.parts):
            yield p, rel.as_posix()


DIST.mkdir(exist_ok=True)
for skill in sorted(p for p in (ROOT / 'skills').iterdir() if (p / 'SKILL.md').is_file()):
    files = list(skill_files(skill)) + [(ROOT / 'LICENSE', 'LICENSE')]
    variants = [('', skill.name + '/')]
    if skill.name not in NEEDS_MCP:
        variants.append(('-gemini', ''))
    for suffix, prefix in variants:
        out = DIST / f'{skill.name}{suffix}.zip'
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for path, rel in files:
                z.write(path, prefix + rel)
        print(f'{out.relative_to(ROOT)}: {len(files)} filer')
