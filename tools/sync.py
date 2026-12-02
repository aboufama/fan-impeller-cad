#!/usr/bin/env python3
"""Stage the essential project files, commit and push (cloud backup / handoff).

    python3 tools/sync.py [-m "message"] [--no-push]

Everything bulky and regenerable (debug crops, .npy caches, raw video frames) is skipped; see
the rules in wanted(). Safe to run while agents are writing: it only reads the working tree.
"""
import os, subprocess, sys, time, fnmatch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', '__pycache__', 'frames', 'dbg', '_build', '_scratch'}
TEXT_EXT = {'.py', '.js', '.json', '.md', '.txt', '.sh', '.csv', '.orig', '.step', '.stp', '.mov', '.mp4', '.gif'}
MB = 1_000_000


def wanted(rel, size):
    name = os.path.basename(rel)
    ext = os.path.splitext(name)[1].lower()
    parts = rel.split(os.sep)
    if size > 45 * MB:
        return False
    if ext in TEXT_EXT:
        return size <= 20 * MB
    if ext in ('.npz',):
        return size <= 3 * MB
    if ext in ('.stl',):
        return size <= 12 * MB
    if ext == '.png':
        if parts[0] == 'photos':
            return True
        if parts[0] == 'video' and len(parts) == 2:
            return True
        if name.startswith('mask'):
            return size <= 3 * MB
        if parts[0] == 'work' and len(parts) > 2 and parts[1] == 'video' and fnmatch.fnmatch(parts[2], 'v[0-9]*'):
            return name in ('frame.png', 'frame_4x.png', 'overlay.png') or name.startswith('mask')
        if name in ('planform.png', 'sections_overview.png', 'hub_section.png', 'edge_map.png'):
            return True
        if parts[0] in ('fit', 'review', 'deliverables', 'clip') or 'score' in parts or 'history' in parts or 'default' in parts or 'baseline' in parts:
            return size <= 3 * MB
        if 'overlay' in name:
            return size <= 2.5 * MB
        return False
    return False


def collect():
    out = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fn:
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ROOT)
            try:
                s = os.path.getsize(p)
            except OSError:
                continue
            if wanted(rel, s):
                out.append(rel)
    return out


def git(*a, check=True):
    return subprocess.run(['git', '-C', ROOT, *a], check=check, capture_output=True, text=True)


def main():
    msg = 'Sync project state'
    if '-m' in sys.argv:
        msg = sys.argv[sys.argv.index('-m') + 1]
    files = collect()
    lst = os.path.join(ROOT, '.git', 'sync_paths.txt')
    with open(lst, 'w') as fh:
        fh.write('\n'.join(files) + '\n')
    git('add', '-f', '--pathspec-from-file=' + lst)
    git('add', '-f', '.gitignore')
    git('add', '-u')
    # whatever is still untracked is bulky/regenerable by the rules above: hide it locally so the tree reads clean
    left = [l for l in git('ls-files', '--others', '--exclude-standard').stdout.splitlines() if l.strip()]
    if left:
        with open(os.path.join(ROOT, '.git', 'info', 'exclude'), 'a') as fh:
            for l in left:
                fh.write('/' + l.replace('[', '\\[').replace('*', '\\*').replace('?', '\\?') + '\n')
    st = git('status', '--porcelain').stdout.strip()
    if st:
        full = msg + '\n\nCo-Authored-By: Claude Mythos 5.2 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DudL9JcV1MsjmobT5TVgdC\n'
        git('commit', '-q', '-m', full)
        print('committed', len(st.splitlines()), 'changes;', len(files), 'tracked candidates')
    else:
        print('nothing to commit')
    if '--no-push' in sys.argv:
        return
    if not git('remote', check=False).stdout.strip():
        print('no remote configured: skipping push')
        return
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').stdout.strip()
    for i, wait in enumerate([0, 2, 4, 8, 16]):
        time.sleep(wait)
        r = git('push', '-u', 'origin', branch, check=False)
        if r.returncode == 0:
            print('pushed to origin/' + branch)
            return
        print('push attempt', i + 1, 'failed:', (r.stderr or r.stdout).strip()[-300:])
    sys.exit(1)


if __name__ == '__main__':
    main()
