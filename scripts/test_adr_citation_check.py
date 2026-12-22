"""Offline tests of the ADR citation check and its place in the pre-push hook.

Each test builds a disposable Git repository. The tests never push, never call
the network and never touch the real working copy.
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


class AdrCitationTests(unittest.TestCase):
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

    def run_check(self, stdin_text):
        return subprocess.run(['bash', 'scripts/check-adr-citation.sh'], cwd=self.root,
                              env=self.env, input=stdin_text, text=True, capture_output=True)

    def update(self, sha, remote_sha=ZERO):
        return 'refs/heads/main %s refs/heads/main %s\n' % (sha, remote_sha)

    def test_dirty_draft_does_not_block_clean_commit(self):
        self.write_doc('ROADMAP.md', CLEAN)
        sha = self.commit()
        self.write_doc('ROADMAP.md', CITING)  # uncommitted draft
        done = self.run_check(self.update(sha))
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_citation_in_published_commit_blocks(self):
        for name in ('ARCHITECTURE.md', 'ROADMAP.md', 'CONSTITUTION.md'):
            with self.subTest(name=name):
                self.write_doc(name, CITING)
                sha = self.commit(name)
                done = self.run_check(self.update(sha))
                self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                self.assertIn('ADR-0007', done.stdout)
                self.write_doc(name, CLEAN)
                self.commit('clean ' + name)

    def test_citation_removed_in_working_copy_still_blocks(self):
        self.write_doc('ROADMAP.md', CITING)
        sha = self.commit()
        self.write_doc('ROADMAP.md', CLEAN)  # uncommitted fix is not published
        done = self.run_check(self.update(sha))
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)

    def test_backlog_is_exempt(self):
        self.write_doc('BACKLOG.md', CITING)
        sha = self.commit()
        self.assertEqual(self.run_check(self.update(sha)).returncode, 0)

    def test_no_ref_updates_is_not_applicable(self):
        self.write_doc('ROADMAP.md', CITING)
        self.commit()
        for text in ('', self.update(ZERO, 'a' * 40)):
            with self.subTest(text=text):
                done = self.run_check(text)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn('N/A', done.stdout)

    def test_malformed_input_fails_closed(self):
        for text in (' \n', 'refs/heads/main\n', 'a b c\n', 'refs/heads/main zz refs/heads/main %s\n' % ZERO):
            with self.subTest(text=text):
                done = self.run_check(text)
                self.assertEqual(done.returncode, 2, done.stdout + done.stderr)

    def test_deletion_next_to_published_commit_still_checks_it(self):
        self.write_doc('ROADMAP.md', CITING)
        sha = self.commit()
        text = 'refs/heads/gone %s refs/heads/gone %s\n' % (ZERO, 'a' * 40) + self.update(sha)
        self.assertEqual(self.run_check(text).returncode, 1)

    def test_unreadable_input_fails_closed(self):
        directory = os.open(str(self.root), os.O_RDONLY)  # reading it fails
        self.addCleanup(os.close, directory)
        done = subprocess.run(['bash', 'scripts/check-adr-citation.sh'], cwd=self.root,
                              env=self.env, stdin=directory, text=True, capture_output=True)
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertIn('cannot read', done.stdout)
        self.assertNotIn('N/A', done.stdout)

    def test_unknown_commit_fails_closed(self):
        done = self.run_check(self.update('b' * 40))
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)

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
