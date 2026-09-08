#!/usr/bin/env python3
"""Read-only, bounded inventory. Lists metadata and paths, never file bodies."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

PRUNE = {'.git', 'node_modules', '.next', 'dist', 'build', '.venv', 'venv',
         '__pycache__', 'target', 'vendor', '.turbo', '.cache'}


def git(root, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    return subprocess.run(['git', '-C', str(root), *args], stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env, check=False)


def inside(path, root):
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def relative_input(value, root):
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError('Paths must be relative and remain inside project-root')
    if not inside((root / path).resolve(), root):
        raise ValueError('Path resolves outside project-root')
    return path.as_posix()


def names(root, *args):
    result = git(root, *args)
    if result.returncode:
        raise ValueError('Git could not enumerate the requested change range')
    return {os.fsdecode(x) for x in result.stdout.split(b'\0') if x}


def bounded(values, limit):
    return {'items': values[:limit], 'total': len(values), 'truncated': len(values) > limit}


def rule_level(directory, fallback):
    selected = None
    candidates = []
    for name in dict.fromkeys(['AGENTS.override.md', 'AGENTS.md'] + fallback):
        p = directory / name
        if not p.exists() and not p.is_symlink():
            continue
        row = {'path': str(p), 'symlink': p.is_symlink()}
        if p.is_symlink():
            row['target'] = os.readlink(p)
        if p.is_file():
            row['bytes'] = p.stat().st_size
            row['state'] = 'nonempty' if row['bytes'] else 'empty'
            if row['bytes'] and selected is None:
                selected = str(p)
        else:
            row['state'] = 'broken-or-not-file'
        candidates.append(row)
    return {'directory': str(directory), 'selected_candidate': selected, 'candidates': candidates}


def inventory(args):
    root = Path(args.project_root).resolve()
    if not root.is_dir():
        raise ValueError('project-root is not a directory')
    explicit = {relative_input(p, root) for p in args.path}
    for name in args.fallback_name:
        if Path(name).name != name or name in {'.', '..'}:
            raise ValueError('Fallback must be a single filename')
    warnings = []
    try:
        check = git(root, 'rev-parse', '--show-toplevel')
    except FileNotFoundError:
        check = None
        warnings.append('Git is unavailable; derive the change scope from the task and explicit paths')
    git_root = Path(os.fsdecode(check.stdout).strip()).resolve() if check and check.returncode == 0 else None
    if git_root and not inside(root, git_root):
        raise ValueError('Git work tree does not contain project-root; check Git environment overrides')
    info = {'root': str(git_root) if git_root else None, 'head': None, 'branch': None, 'base': None}
    changed = set(explicit)
    if git_root:
        head = git(root, 'rev-parse', '--verify', 'HEAD')
        info['head'] = os.fsdecode(head.stdout).strip() if head.returncode == 0 else None
        branch = git(root, 'symbolic-ref', '--quiet', '--short', 'HEAD')
        info['branch'] = os.fsdecode(branch.stdout).strip() if branch.returncode == 0 else None
        changed |= names(root, 'diff', '--name-only', '--no-renames', '-z', '--relative', '--', '.')
        changed |= names(root, 'diff', '--cached', '--name-only', '--no-renames', '-z', '--relative', '--', '.')
        changed |= names(root, 'ls-files', '--others', '--exclude-standard', '-z', '--', '.')
        if args.base:
            if args.base.startswith('-') or not info['head']:
                raise ValueError('--base requires an existing commit and a valid ref')
            base = git(root, 'rev-parse', '--verify', '--end-of-options', args.base + '^{commit}')
            if base.returncode:
                raise ValueError('--base does not resolve to a commit')
            info['base'] = os.fsdecode(base.stdout).strip()
            changed |= names(root, 'diff', '--name-only', '--no-renames', '-z', '--relative',
                             info['base'], info['head'], '--', '.')
        elif not changed:
            warnings.append('No working-tree paths; completed commits and task facts may still require closeout. Supply a known --base or --path')
    elif args.base:
        raise ValueError('--base requires a Git repository')
    else:
        warnings.append('No Git repository; use the task, source materials and explicit paths as the change baseline')

    # Do not follow directory symlinks or enumerate excluded build/cache trees.
    markdown = []
    full_dirs = set()
    if args.scope == 'full':
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in PRUNE and not (Path(current) / d).is_symlink())
            if any(n in files for n in ['AGENTS.override.md', 'AGENTS.md'] + args.fallback_name):
                full_dirs.add(Path(current))
            markdown.extend(str((Path(current) / f).relative_to(root)) for f in files
                            if Path(f).suffix.lower() in {'.md', '.mdx'})
    scope_paths = []
    relevant_dirs = set(full_dirs)
    for rel in sorted(changed):
        p = root / rel
        # Changed symlink filenames are retained, but their destinations are never traversed.
        if Path(rel).is_absolute() or '..' in Path(rel).parts:
            warnings.append('Git returned a path outside the requested project; omitted')
            continue
        scope_paths.append(rel)
        parent = p.parent
        while inside(parent, root):
            relevant_dirs.add(parent)
            if parent == root:
                break
            parent = parent.parent

    chain = [root]
    if git_root:
        p = root
        while p != git_root:
            p = p.parent
            chain.append(p)
    chain.reverse()
    codex_home = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex')))
    global_rule = rule_level(codex_home, [])
    chain_rules = [rule_level(d, args.fallback_name) for d in chain]
    nested_rules = [rule_level(d, args.fallback_name) for d in sorted(relevant_dirs - set(chain))]
    nested_rules = [r for r in nested_rules if r['candidates']]
    return {
        'schema_version': 2, 'project_root': str(root), 'scope': args.scope,
        'git': info, 'delta_paths': bounded(scope_paths, args.limit),
        'markdown': bounded(sorted(markdown), args.limit) if args.scope == 'full' else None,
        'global_rule': global_rule, 'project_rule_candidates': bounded(chain_rules, args.limit),
        'nested_rule_candidates': bounded(nested_rules, args.limit),
        'rule_status': 'documented-order candidates; actual host injection and configuration require verification',
        'warnings': warnings,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=['delta', 'full'], default='delta')
    parser.add_argument('--base', help='Known commit/ref; includes committed differences through HEAD')
    parser.add_argument('--path', action='append', default=[], help='Task path relative to project-root; repeatable')
    parser.add_argument('--fallback-name', action='append', default=[])
    parser.add_argument('--limit', type=int, default=100)
    parser.add_argument('project_root')
    args = parser.parse_args()
    if args.limit < 1:
        parser.error('--limit must be positive')
    try:
        result = inventory(args)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
