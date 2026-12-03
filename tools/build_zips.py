#!/usr/bin/env python3
"""Bygger upload-klare zip-filer i dist/. Kun standardbibliotek.

<skill>.zip         skill-mappen øverst (Claude, ChatGPT, Copilot m.fl.)
<skill>-gemini.zip  SKILL.md i roden af zip-filen (Gemini)
"""
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / 'dist'
SKIP_NAMES = {'.DS_Store'}
SKIP_DIRS = {'__pycache__', '__MACOSX', 'node_modules'}


def skill_files(skill):
    for p in sorted(skill.rglob('*')):
        rel = p.relative_to(skill)
        if p.is_file() and p.name not in SKIP_NAMES and not SKIP_DIRS.intersection(rel.parts):
            yield p, rel.as_posix()


DIST.mkdir(exist_ok=True)
for skill in sorted(p for p in (ROOT / 'skills').iterdir() if (p / 'SKILL.md').is_file()):
    files = list(skill_files(skill)) + [(ROOT / 'LICENSE', 'LICENSE')]
    for suffix, prefix in (('', skill.name + '/'), ('-gemini', '')):
        out = DIST / f'{skill.name}{suffix}.zip'
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            for path, rel in files:
                z.write(path, prefix + rel)
        print(f'{out.relative_to(ROOT)}: {len(files)} filer')
