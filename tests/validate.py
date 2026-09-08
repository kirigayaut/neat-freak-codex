#!/usr/bin/env python3
"""Validate package structure and evaluation definitions, not model behavior."""
import ast
import json
from pathlib import Path
import re
import stat

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT/'neat-freak'


def main():
    text = (SKILL/'SKILL.md').read_text()
    header = text.split('---', 2)[1]
    assert re.search(r'^name: neat-freak$', header, re.M)
    version = re.search(r'\n  version: "([^"]+)"', header).group(1)
    assert version in (ROOT/'README.md').read_text(), 'README version differs'
    assert len(text.splitlines()) < 200, 'Entrypoint has grown; review progressive disclosure'
    for p in SKILL.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', p.read_text()):
            if target.startswith(('https://', 'http://', '#')):
                continue
            assert (p.parent/target.split('#')[0]).exists(), f'Missing local reference: {p}: {target}'
    for p in (SKILL/'scripts').glob('*.py'):
        ast.parse(p.read_text(), filename=str(p))
    assert (SKILL/'scripts/audit-inventory.sh').stat().st_mode & stat.S_IXUSR
    data = json.loads((ROOT/'tests/evals.json').read_text())
    assert data['skill_name'] == 'neat-freak'
    ids = [e['id'] for e in data['evals']]
    assert len(ids) == len(set(ids))
    for e in data['evals']:
        assert e['prompt'] and e['expected_output'] and e['expectations']
        for f in e['files']:
            assert not Path(f).is_absolute() and (ROOT/f).exists(), f'Missing fixture: {f}'
    triggers = json.loads((ROOT/'tests/trigger-eval.json').read_text())
    assert len({e['query'] for e in triggers}) == len(triggers)
    assert all(isinstance(e['should_trigger'], bool) for e in triggers)
    for p in ROOT.rglob('*'):
        if p.is_file() and p.suffix in {'.md','.json','.py','.sh','.yaml'}:
            assert ('/Users/'+'kirigayayouta') not in p.read_text(errors='ignore'), 'Private path in distribution'
    print(f'Package {version}: structure and links valid; {len(data["evals"])} behavior definitions and '
          f'{len(triggers)} trigger definitions valid. Model execution is not evaluated by this script.')


if __name__ == '__main__':
    main()
