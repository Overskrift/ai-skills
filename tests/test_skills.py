"""Røgtest af begge skills med opdigtede data. Kør: python3 -m unittest discover tests

Skill-mappen kopieres til en midlertidig mappe uden node_modules, så testen
fanger det, hvis en skill kommer til at kræve installation af pakker.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / 'tests' / 'fixtures'


class SkillTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / 'work'
        self.work.mkdir()
        self.skills = Path(tmp.name) / 'skills'
        shutil.copytree(ROOT / 'skills', self.skills,
                        ignore=shutil.ignore_patterns('node_modules', '__pycache__', '*.zip'))

    def run_cmd(self, *args):
        env = {k: v for k, v in os.environ.items() if k != 'NODE_PATH'}
        res = subprocess.run([str(a) for a in args], cwd=self.work, env=env,
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res.stdout


class MedieomtaleAnalyse(SkillTest):
    def test_pipeline(self):
        skill = self.skills / 'medieomtale-analyse'
        s = skill / 'scripts'
        py = sys.executable
        self.run_cmd(py, s / 'compute_metrics.py', FIXTURES / 'eksempel.json',
                     '--outdir', '.', '--org-name', 'Eksempelfestivalen')
        self.run_cmd(py, s / 'resolve_topics.py', 'metrics.json', 'substantive.json',
                     FIXTURES / 'topics.json', '--out', 'topics_resolved.json')
        self.run_cmd(py, s / 'render_html.py', 'metrics.json', 'topics_resolved.json',
                     '--logo', skill / 'assets' / 'overskrift-logo.svg', '--out', 'rapport.html')
        self.run_cmd('node', s / 'render_pptx.js', 'metrics.json', 'topics_resolved.json',
                     '--logo', skill / 'assets' / 'overskrift-logo.png', '--out', 'rapport.pptx')
        self.assertIn('Eksempelfestivalen', (self.work / 'rapport.html').read_text(encoding='utf-8'))
        with zipfile.ZipFile(self.work / 'rapport.pptx') as z:
            slides = [n for n in z.namelist()
                      if n.startswith('ppt/slides/slide') and n.endswith('.xml')]
        self.assertEqual(len(slides), 7)


class SoegeprofilAudit(SkillTest):
    def test_alle_kommandoer(self):
        script = self.skills / 'overskrift-soegeprofil-audit' / 'scripts' / 'overskrift_audit.py'
        raw = FIXTURES / 'eksempel.json'
        term = '"Eksempelfestivalen" festival* -opskrift'

        def audit(*args):
            return self.run_cmd(sys.executable, script, *args)

        self.assertIn('Udtryk (3)', audit('lint', term))
        audit('prepare', raw, '--out', 'hits.jsonl')
        self.assertIn('festival', audit('expansions', '--term', term, '--raw', raw))
        audit('sample', '--hits', 'hits.jsonl', '--n', '8', '--out', 'sample.jsonl')
        self.assertIn('Eksempelfestivalen', audit('inspect', '--raw', raw, '--ids', '1,2'))
        audit('mark', '--hits', 'sample.jsonl', '--noise', '4', '--unsure', '3')
        self.assertTrue(audit('attribute', '--term', term, '--hits', 'sample.jsonl',
                              '--population', '12').strip())


if __name__ == '__main__':
    unittest.main()
