#!/usr/bin/env python3
"""Tests for qa/ci_publish.py against a throwaway local bare remote. Stdlib + git only. Run: python qa/test_ci_publish.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ci_publish as P

EVID = 'qa/evidence/b1-runs/7-1'
BINARIES = ('.webp', '.png', '.mp4')


def git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, check=True, text=True, capture_output=True).stdout.strip()


def put(root, rel, text):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text)


def commit(repo, message):
    git(repo, 'add', '-A')
    git(repo, '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', message)


class Publish(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.origin, self.build = self.tmp / 'origin.git', self.tmp / 'build'
        git(self.tmp, 'init', '-q', '--bare', '-b', 'b1', str(self.origin))
        git(self.tmp, 'clone', '-q', str(self.origin), str(self.build))
        git(self.build, 'checkout', '-q', '-b', 'b1')
        for rel in P.SUCCESS_FILES:
            if not rel.endswith('dz-seal-coin.webp'):
                put(self.build, rel, 'old\n')
        put(self.build, 'CONTINUATION.md', '<!-- B1-AUTO-BEGIN -->\nall PASS\n<!-- B1-AUTO-END -->\n')
        put(self.build, 'qa/b1-results.json', json.dumps(dict(all_pass=True, tests=[], source_sha='older', run_url='older')))
        put(self.build, 'qa/b1-run-status.json', '{"status":"passed"}')
        (self.build / 'qa').mkdir(exist_ok=True)
        shutil.copy(P.__file__, self.build / 'qa' / 'ci_publish.py')
        commit(self.build, 'base')
        git(self.build, 'push', '-q', 'origin', 'b1')
        self.sha = git(self.build, 'rev-parse', 'HEAD')

    # -- what a CI run leaves in the build tree
    def generate(self):
        for rel in P.SUCCESS_FILES:
            if rel.endswith('.webp'):
                put(self.build, rel, 'regenerated\n')
        put(self.build, 'assets/untracked-extra.webp', 'x')
        put(self.build, f'{EVID}/engine_t0.00.png', 'x')
        put(self.build, f'{EVID}/B1-current-playback.mp4', 'x')
        put(self.build, f'{EVID}/logs/summary.txt', 'build_standalone rc=0\nb1_checks rc=1\n')
        put(self.build, f'{EVID}/logs/b1_checks.log', 'FAIL ref06\n')

    def results(self, ok, **over):
        r = dict(all_pass=ok, tests=[dict(name='ref06', result='PASS' if ok else 'FAIL')], source_sha=self.sha,
                 run_url='run/7', generated_at='2030-01-01T00:00:01Z')
        r.update(over)
        put(self.build, 'qa/b1-results.json', json.dumps(r))

    def publish(self, mode, steps=None):
        env = dict(os.environ, BRANCH='b1', SOURCE_SHA=self.sha, RUN_URL='run/7', RUN_STARTED_AT='2030-01-01T00:00:00Z',
                   EVIDENCE_DIR=EVID, ARTIFACT_NAME='b1-evidence-7', STEPS_JSON=json.dumps(steps or {'qa': {'outcome': 'failure'}}))
        env.pop('GITHUB_STEP_SUMMARY', None)
        return subprocess.run([sys.executable, 'qa/ci_publish.py', mode], cwd=self.build, env=env, text=True, capture_output=True)

    def remote(self, rel):
        return git(self.origin, 'show', f'b1:{rel}')

    def changed(self):
        return git(self.origin, 'diff', '--name-only', 'b1~1', 'b1').split('\n')

    def test_failure_after_asset_generation(self):
        self.generate()
        self.results(False)
        dirty = git(self.build, 'status', '--porcelain')
        r = self.publish('failure')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse([p for p in self.changed() if p.endswith(BINARIES) or p.startswith('assets/')])
        s = json.loads(self.remote('qa/b1-run-status.json'))
        self.assertEqual((s['status'], s['source_sha'], s['run_url'], s['b1_results']), ('failed', self.sha, 'run/7', 'current'))
        self.assertEqual((s['failed_steps'], s['failed_checks']), (['b1_checks'], ['ref06']))
        self.assertEqual((s['evidence']['artifact'], s['evidence']['directory']), ('b1-evidence-7', EVID))
        self.assertIn(f'{EVID}/logs/b1_checks.log', self.changed())
        self.assertEqual(git(self.build, 'status', '--porcelain'), dirty, 'the build tree must not be touched')
        self.assertEqual(git(self.build, 'rev-parse', 'HEAD'), self.sha)

    def test_old_all_pass_is_never_current(self):
        for stale in (None, dict(source_sha='older'), dict(run_url='run/6'), dict(generated_at='2029-12-31T23:59:59Z')):
            with self.subTest(stale=stale):
                if stale:
                    self.results(True, **stale)
                r = self.publish('failure')
                self.assertEqual(r.returncode, 0, r.stderr)
                d = json.loads(self.remote('qa/b1-results.json'))
                self.assertEqual((d['all_pass'], d['status'], d['source_sha']), (False, 'not_produced', self.sha))
                self.assertIn('Latest B1 run FAILED', self.remote('docs/B1_RESULTS.md'))
                self.assertEqual(self.remote('CONTINUATION.md').count(P.BEGIN), 1)

    def test_failure_before_qa(self):
        r = self.publish('failure', {'prepare_assets_b1': {'outcome': 'failure'}, 'qa': {'outcome': 'skipped'}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(self.remote('qa/b1-run-status.json'))['failed_steps'], ['prepare_assets_b1'])

    def push_from_elsewhere(self, rel, text):
        other = self.tmp / 'other'
        git(self.tmp, 'clone', '-q', '-b', 'b1', str(self.origin), str(other))
        put(other, rel, text)
        commit(other, 'someone else')
        git(other, 'push', '-q', 'origin', 'b1')

    def test_branch_moved_and_push_rejected_once(self):
        self.push_from_elsewhere('notes.txt', 'keep me\n')
        hook, flag = self.origin / 'hooks' / 'pre-receive', self.tmp / 'rejected'
        hook.write_text(f'#!/bin/sh\n[ -f "{flag}" ] && exit 0\ntouch "{flag}"; exit 1\n')
        hook.chmod(0o755)
        r = self.publish('failure')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('attempt 2', r.stdout)
        self.assertEqual(self.remote('notes.txt'), 'keep me')

    def test_push_always_rejected_is_an_error(self):
        hook = self.origin / 'hooks' / 'pre-receive'
        hook.write_text('#!/bin/sh\nexit 1\n')
        hook.chmod(0o755)
        r = self.publish('failure')
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(git(self.origin, 'rev-parse', 'b1'), self.sha)

    def test_success_publishes_with_dirty_tree(self):
        self.generate()
        self.results(True)
        put(self.build, 'qa/unrelated-tracked-noise.txt', 'x')
        r = self.publish('success', {'qa': {'outcome': 'success'}})
        self.assertEqual(r.returncode, 0, r.stderr)
        changed = set(self.changed())
        self.assertTrue({'assets/dz-seal-coin.webp', f'{EVID}/engine_t0.00.png', 'qa/b1-run-status.json'} <= changed)
        self.assertFalse({'assets/untracked-extra.webp', 'qa/unrelated-tracked-noise.txt'} & changed)
        self.assertEqual(json.loads(self.remote('qa/b1-run-status.json'))['status'], 'passed')

    def test_success_refuses_stale_or_failing_results(self):
        self.generate()
        for ok, over in ((False, {}), (True, dict(source_sha='older'))):
            self.results(ok, **over)
            self.assertNotEqual(self.publish('success').returncode, 0)
        self.assertEqual(git(self.origin, 'rev-parse', 'b1'), self.sha)

    def test_success_does_not_overwrite_a_newer_change(self):
        self.generate()
        self.results(True)
        self.push_from_elsewhere('CONTINUATION.md', 'edited by a person\n')
        r = self.publish('success')
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.remote('CONTINUATION.md'), 'edited by a person')


if __name__ == '__main__':
    unittest.main(verbosity=2)
