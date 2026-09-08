"""Exercise observable inventory behavior in isolated temporary repositories."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'neat-freak/scripts/audit_inventory.py'


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / 'project'
        self.root.mkdir()

    def write(self, rel, text='fixture'):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True,
                              capture_output=True).stdout.decode().strip()

    def init(self):
        self.git('init', '-q')

    def commit(self):
        self.git('add', '.')
        self.git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def run_scan(self, *args, root=None, ok=True, shell=False):
        command = ['bash', str(SCRIPT.with_name('audit-inventory.sh'))] if shell else [sys.executable, str(SCRIPT)]
        p = subprocess.run(command + list(args) + [str(root or self.root)], capture_output=True, text=True)
        if not ok:
            self.assertNotEqual(p.returncode, 0)
            return p
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stderr, '')
        return json.loads(p.stdout)

    def test_non_git_explicit_unicode_path_and_no_content(self):
        self.write('资料/决定.md', 'DO_NOT_EMIT_FILE_BODY')
        d = self.run_scan('--path', '资料/决定.md')
        self.assertIsNone(d['git']['root'])
        self.assertEqual(d['delta_paths']['items'], ['资料/决定.md'])
        self.assertNotIn('DO_NOT_EMIT_FILE_BODY', json.dumps(d))

    def test_unborn_git_handles_staged_and_untracked(self):
        self.init()
        self.write('staged.md'); self.git('add', 'staged.md')
        self.write('untracked.md')
        d = self.run_scan()
        self.assertIsNone(d['git']['head'])
        self.assertEqual(set(d['delta_paths']['items']), {'staged.md', 'untracked.md'})

    def test_subproject_never_includes_sibling_changes(self):
        self.init(); self.write('a/a.md'); self.write('b/sibling.md'); base = self.commit()
        self.write('a/a.md', 'new'); self.write('b/sibling.md', 'new'); self.commit()
        self.write('a/new.md'); self.write('b/other.md')
        d = self.run_scan('--base', base, root=self.root/'a')
        self.assertEqual(set(d['delta_paths']['items']), {'a.md', 'new.md'})
        self.assertNotIn('sibling.md', json.dumps(d))
        self.assertNotIn('other.md', json.dumps(d))

    def test_clean_committed_changes_require_known_base(self):
        self.init(); self.write('README.md'); base = self.commit()
        self.write('README.md', 'new'); self.commit()
        empty = self.run_scan()
        self.assertEqual(empty['delta_paths']['items'], [])
        self.assertTrue(empty['warnings'])
        d = self.run_scan('--base', base)
        self.assertEqual(d['delta_paths']['items'], ['README.md'])

    def test_rename_delete_and_special_filenames(self):
        self.init(); self.write('old name.md'); self.write('delete.md'); self.commit()
        (self.root/'old name.md').rename(self.root/'新\nname.md')
        (self.root/'delete.md').unlink(); self.git('add', '-A')
        d = self.run_scan()
        self.assertEqual(set(d['delta_paths']['items']), {'old name.md', '新\nname.md', 'delete.md'})

    def test_full_prunes_cache_and_external_directory_symlink(self):
        self.write('keep.md'); self.write('node_modules/hidden.md'); self.write('.git/hidden.md')
        external = Path(self.temp.name)/'outside'; external.mkdir(); (external/'outside.md').write_text('secret')
        (self.root/'link').symlink_to(external, target_is_directory=True)
        d = self.run_scan('--scope', 'full')
        self.assertEqual(d['markdown']['items'], ['keep.md'])

    def test_list_limit_discloses_truncation(self):
        for i in range(5): self.write(str(i)+'.md')
        d = self.run_scan('--scope', 'full', '--limit', '2')
        self.assertEqual(len(d['markdown']['items']), 2)
        self.assertEqual(d['markdown']['total'], 5)
        self.assertTrue(d['markdown']['truncated'])

    def test_rule_priority_empty_override_and_nested_rules(self):
        self.init(); self.write('AGENTS.override.md', ''); self.write('AGENTS.md', 'RULE_BODY_SECRET')
        self.write('sub/AGENTS.override.md', 'deep'); self.write('sub/AGENTS.md', 'lower'); self.write('sub/f.md')
        d = self.run_scan()
        self.assertEqual(d['project_rule_candidates']['items'][-1]['selected_candidate'], str(self.root/'AGENTS.md'))
        self.assertEqual(d['nested_rule_candidates']['items'][0]['selected_candidate'], str(self.root/'sub/AGENTS.override.md'))
        self.assertNotIn('RULE_BODY_SECRET', json.dumps(d))

    def test_fallback_requires_explicit_configuration(self):
        self.write('TEAM.md')
        self.assertIsNone(self.run_scan()['project_rule_candidates']['items'][0]['selected_candidate'])
        d = self.run_scan('--fallback-name', 'TEAM.md')
        self.assertEqual(d['project_rule_candidates']['items'][0]['selected_candidate'], str(self.root/'TEAM.md'))

    def test_bad_base_and_no_git_base_fail_clearly(self):
        self.run_scan('--base', 'HEAD', ok=False)
        self.init(); self.run_scan('--base', 'HEAD', ok=False)
        self.write('x'); self.commit(); self.run_scan('--base', 'does-not-exist', ok=False)

    def test_explicit_paths_cannot_escape_scope(self):
        self.run_scan('--path', '../outside.md', ok=False)
        self.run_scan('--path', '/tmp/outside.md', ok=False)
        external = Path(self.temp.name)/'external'; external.mkdir()
        (self.root/'link').symlink_to(external, target_is_directory=True)
        self.run_scan('--path', 'link/outside.md', ok=False)

    def test_scan_preserves_files_and_git_index(self):
        self.init(); self.write('a.md'); self.commit(); self.write('a.md', 'dirty')
        def snapshot():
            return {str(p.relative_to(self.root)):(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns)
                    for p in self.root.rglob('*') if p.is_file()}
        before = snapshot(); self.run_scan('--scope', 'full'); self.assertEqual(snapshot(), before)

    def test_detached_head(self):
        self.init(); self.write('x'); sha = self.commit(); self.git('checkout', '--detach', '-q', sha)
        d = self.run_scan(); self.assertIsNone(d['git']['branch']); self.assertEqual(d['git']['head'], sha)

    def test_shell_entrypoint(self):
        self.write('x.md'); self.assertEqual(self.run_scan('--scope', 'full', shell=True)['markdown']['items'], ['x.md'])

    def test_external_git_worktree_override_fails_without_looping(self):
        self.init()
        external = Path(self.temp.name) / 'external'
        external.mkdir()
        env = dict(os.environ, GIT_DIR=str(self.root / '.git'), GIT_WORK_TREE=str(external))
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.root)], env=env,
                                capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('does not contain project-root', result.stderr)


if __name__ == '__main__':
    unittest.main()
