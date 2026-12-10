#!/usr/bin/env python3
"""Publish a B1 run's status to the branch. Usage: python qa/ci_publish.py success|failure

The commit is made in a throwaway worktree of the CURRENT remote branch tip, so the dirty build tree is never staged,
rebased or reset. A rejected push (someone else pushed first) is retried from the new tip. Nothing is ever forced.
success: publishes the regenerated assets, reports and evidence; requires all-pass results written by THIS run.
failure: publishes status and text diagnostics only (no images, video or assets). Reports left by an earlier run are
         replaced by an explicit "not produced" record and older PASS documents get a FAILED banner.
Environment: BRANCH SOURCE_SHA RUN_URL RUN_STARTED_AT EVIDENCE_DIR ARTIFACT_NAME [STEPS_JSON GITHUB_RUN_ID]"""
import datetime, json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ATTEMPTS = 5
SUCCESS_FILES = [f'assets/{n}.webp' for n in ('scene-static', 'foreground-plants', 'envelope-body-open', 'front-pocket',
                 'invitation-card-rect', 'top-lip', 'dz-seal-coin')] + [
                 'qa/b1-results.json', 'qa/b1-generator-report.json', 'docs/B1_RESULTS.md', 'CONTINUATION.md']
STATUS = 'qa/b1-run-status.json'
BEGIN, END = '<!-- B1-LATEST-RUN-BEGIN -->', '<!-- B1-LATEST-RUN-END -->'


def git(*args, cwd=ROOT, check=True):
    return subprocess.run(['git', *args], cwd=cwd, check=check, text=True, capture_output=True)


def current_report(path, env):
    """The JSON report, only if THIS run wrote it (same source commit, same run, not older than the run); else None."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    ok = data.get('source_sha') == env['SOURCE_SHA'] and data.get('run_url') == env['RUN_URL']
    if 'generated_at' in data:
        ok = ok and data['generated_at'] >= env['RUN_STARTED_AT']
    return data if ok else None


def failed_steps(env):
    names = []
    summary = ROOT / env['EVIDENCE_DIR'] / 'logs' / 'summary.txt'
    if summary.is_file():
        names = [line.split(' rc=')[0] for line in summary.read_text().split('\n') if ' rc=' in line and not line.endswith(' rc=0')]
    steps = json.loads(env.get('STEPS_JSON') or '{}')
    # `qa` is described by its inner steps above; it uses continue-on-error, so its failure shows in `outcome`.
    names += [k for k, v in steps.items() if k != 'qa' and v.get('outcome') == 'failure']
    if not names and steps.get('qa', {}).get('outcome') == 'failure':
        names = ['qa']
    return names or ['unidentified']


def banner(path, text, after=None):
    """Insert or replace the latest-run banner. `after` places it inside a block that a later success regenerates."""
    if not path.is_file():
        return False
    s = path.read_text(encoding='utf-8')
    if BEGIN in s and END in s:
        s = s[:s.index(BEGIN)] + s[s.index(END) + len(END):].lstrip('\n')
    block = f'{BEGIN}\n{text}\n{END}\n\n'
    at = s.index(after) + len(after) + 1 if after and after in s else 0
    path.write_text(s[:at] + block + s[at:], encoding='utf-8')
    return True


def write_failure(tree, env, status):
    """Write the failure record into the clean worktree. Returns the paths to commit."""
    paths = [STATUS, 'qa/b1-results.json']
    results = current_report(ROOT / 'qa' / 'b1-results.json', env)
    status['b1_results'] = 'current' if results else 'not_produced'
    if not results:
        results = dict(milestone='B1', all_pass=False, status='not_produced', source_sha=env['SOURCE_SHA'],
                       run_url=env['RUN_URL'], tests=[])
    (tree / 'qa' / 'b1-results.json').write_text(json.dumps(results, indent=1), encoding='utf-8')
    status['failed_checks'] = [t['name'] for t in results['tests'] if t['result'] != 'PASS']

    evidence, source = env['EVIDENCE_DIR'], ROOT / env['EVIDENCE_DIR']
    text_files = sorted(source.glob('logs/*.log')) + sorted(source.glob('logs/summary.txt'))
    baseline = current_report(source / 'baseline-results.json', env)
    if baseline:
        text_files.append(source / 'baseline-results.json')
        status['failed_checks'] += [t['name'] for t in baseline['tests'] if t['result'] != 'PASS']
    for f in text_files:
        rel = f'{evidence}/{f.relative_to(source).as_posix()}'
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, tree / rel)
        paths.append(rel)
    status['evidence']['committed_to_branch'] = [p[len(evidence) + 1:] for p in paths if p.startswith(evidence + '/')]

    note = (f"> **Latest B1 run FAILED**: {env['RUN_URL']} (source `{env['SOURCE_SHA']}`). Any PASS text below describes an "
            f"EARLIER run. See `{STATUS}`.")
    if banner(tree / 'docs' / 'B1_RESULTS.md', note):
        paths.append('docs/B1_RESULTS.md')
    if banner(tree / 'CONTINUATION.md', note, after='<!-- B1-AUTO-BEGIN -->'):
        paths.append('CONTINUATION.md')
    return paths


def write_success(tree, tip, env, status):
    # Refuse to overwrite a published path that someone changed after the commit this run built.
    moved = git('diff', '--name-only', env['SOURCE_SHA'], tip, '--', *SUCCESS_FILES).stdout.split()
    if moved:
        raise SystemExit(f'not publishing results: changed on the branch since {env["SOURCE_SHA"]}: {moved}')
    for rel in SUCCESS_FILES:
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, tree / rel)
    shutil.copytree(ROOT / env['EVIDENCE_DIR'], tree / env['EVIDENCE_DIR'], dirs_exist_ok=True)
    status['b1_results'] = 'current'
    status['evidence']['committed_to_branch'] = 'all'
    return [STATUS, env['EVIDENCE_DIR'], *SUCCESS_FILES]


def main():
    mode = sys.argv[1] if len(sys.argv) == 2 else ''
    if mode not in ('success', 'failure'):
        raise SystemExit(__doc__)
    env = dict(os.environ)
    branch = env['BRANCH']
    if mode == 'success':
        results = current_report(ROOT / 'qa' / 'b1-results.json', env)
        if not results or 'generated_at' not in results or results.get('all_pass') is not True:
            raise SystemExit('not publishing: qa/b1-results.json is not an all-pass report from this run')
    run_id = env.get('GITHUB_RUN_ID', 'local')
    message = (f'build(b1): regenerated assets + QA evidence from Actions run {run_id} [skip ci]' if mode == 'success'
               else f'ci(b1): failure status for Actions run {run_id} (no assets committed) [skip ci]')

    for attempt in range(1, ATTEMPTS + 1):
        git('fetch', 'origin', branch)
        tip = git('rev-parse', 'FETCH_HEAD').stdout.strip()
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp) / 'publish'
            git('worktree', 'add', '--detach', str(tree), tip)
            try:
                status = dict(status='passed' if mode == 'success' else 'failed', run_url=env['RUN_URL'],
                              source_sha=env['SOURCE_SHA'], run_started_at=env['RUN_STARTED_AT'],
                              recorded_at=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                              failed_steps=[] if mode == 'success' else failed_steps(env),
                              evidence=dict(artifact=env['ARTIFACT_NAME'], directory=env['EVIDENCE_DIR']))
                paths = write_success(tree, tip, env, status) if mode == 'success' else write_failure(tree, env, status)
                (tree / STATUS).write_text(json.dumps(status, indent=1) + '\n', encoding='utf-8')
                git('add', '-f', '--', *paths, cwd=tree)
                if git('diff', '--cached', '--quiet', cwd=tree, check=False).returncode == 0:
                    print(f'nothing to publish: the branch tip already holds this {mode} record')
                    return
                git('-c', 'user.name=github-actions[bot]',
                    '-c', 'user.email=41898282+github-actions[bot]@users.noreply.github.com',
                    'commit', '-m', message, cwd=tree)
                sha = git('rev-parse', 'HEAD', cwd=tree).stdout.strip()
                push = git('push', 'origin', f'HEAD:refs/heads/{branch}', cwd=tree, check=False)
            finally:
                git('worktree', 'remove', '--force', str(tree), check=False)
        if push.returncode == 0:
            line = f'Published {mode} status as {sha} (attempt {attempt})'
            print(line)
            if env.get('GITHUB_STEP_SUMMARY'):
                with open(env['GITHUB_STEP_SUMMARY'], 'a') as f:
                    f.write(line + '\n')
            return
        print(f'push attempt {attempt}/{ATTEMPTS} rejected:\n{push.stderr}', file=sys.stderr)
        time.sleep(2 * attempt)
    raise SystemExit(f'could not push the {mode} status after {ATTEMPTS} attempts')


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f'git failed: {" ".join(exc.cmd)}\n{exc.stderr}')
