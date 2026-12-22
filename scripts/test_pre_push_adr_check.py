"""Offline tests of the place of the ADR citation check in the pre-push hook.

The check script and its own tests come from ToolTempest (ToolTempest ADR-0026);
these tests cover the call of the script in this repository's hook. Each test
builds a disposable Git repository, never pushes and never calls the network.
The script is installed per checkout, so run ./bootstrap.sh first.
"""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
ZERO = '0' * 40
CLEAN = 'The decision is described in prose.\n'
CITING = 'The decision is described in ADR-0007.\n'


class PrePushAdrCheckTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='ap-adr-check-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {'PATH': os.environ.get('PATH', '/usr/bin:/bin'), 'HOME': tmp.name,
                    'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                    'PYTHONDONTWRITEBYTECODE': '1'}
        self.git('init', '--quiet')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        (self.root / 'scripts').mkdir()
        (self.root / '.githooks').mkdir()
        self.bin = self.root.parent / (self.root.name + '-bin')
        self.bin.mkdir()
        self.addCleanup(shutil.rmtree, self.bin, ignore_errors=True)
        gitleaks = self.bin / 'gitleaks'
        gitleaks.write_text('#!/bin/sh\nexit 0\n')
        gitleaks.chmod(0o755)
        for stub in ('tt_pin_check.py', 'docops.py'):  # installed per checkout, not tracked
            (self.root / 'scripts' / stub).write_text('import sys\nsys.stdin.read()\n')
        (self.root / 'scripts/check-doc-pairing.sh').write_text('exit 0\n')
        self.git('remote', 'add', 'origin', 'https://example.invalid/r.git')
        shutil.copy(ROOT / 'scripts/check-adr-citation.sh', self.root / 'scripts')
        shutil.copy(ROOT / 'scripts/hooks/pre-push', self.root / '.githooks')
        (self.root / 'docs').mkdir()

    def git(self, *args):
        done = subprocess.run(['git', *args], cwd=self.root, env=self.env, text=True,
                              capture_output=True, check=True)
        return done.stdout.strip()

    def write_doc(self, name, text):
        (self.root / 'docs' / name).write_text(text)

    def commit(self, message='c'):
        self.git('add', '-A')
        self.git('commit', '--quiet', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def update(self, sha, remote_sha=ZERO):
        return 'refs/heads/main %s refs/heads/main %s\n' % (sha, remote_sha)

    def run_hook(self, **kwargs):
        env = dict(self.env, PATH=str(self.bin) + os.pathsep + self.env['PATH'])
        return subprocess.run(['bash', '.githooks/pre-push', 'origin'], cwd=self.root, env=env,
                              text=True, capture_output=True, **kwargs)

    def test_hook_runs_no_adr_check_for_empty_input(self):
        self.write_doc('ROADMAP.md', CITING)  # committed and in the working copy
        self.commit()
        done = self.run_hook(input='')
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('ADR citation check: N/A', done.stdout)
        self.assertNotIn('FAIL', done.stdout)

    def test_hook_checks_the_pushed_tip(self):
        self.write_doc('ROADMAP.md', CITING)
        sha = self.commit()
        done = self.run_hook(input=self.update(sha))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn('ADR-0007', done.stdout)
        self.write_doc('ROADMAP.md', CLEAN)
        clean = self.commit('clean')
        self.write_doc('ROADMAP.md', CITING)  # uncommitted draft
        done = self.run_hook(input=self.update(clean))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_hook_blocks_when_its_input_cannot_be_read(self):
        directory = os.open(str(self.root), os.O_RDONLY)  # reading it fails
        self.addCleanup(os.close, directory)
        done = self.run_hook(stdin=directory)
        self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn('All hard checks passed', done.stdout)


if __name__ == '__main__':
    unittest.main()
