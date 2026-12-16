import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tools import install_skill as installer
from tools import validate_repository as validator
from tools.skill_layout import discover_skills

ROOT = Path(__file__).resolve().parents[2]


class InstallTests(unittest.TestCase):
    def test_runtime_packages_keep_dependencies_and_license_but_not_tests(self):
        with tempfile.TemporaryDirectory() as temporary:
            for name in discover_skills(ROOT):
                with self.subTest(skill=name):
                    target = Path(temporary) / name
                    installer.install(ROOT, name, target)
                    self.assertTrue((target / 'SKILL.md').is_file())
                    self.assertTrue((target / 'README.md').is_file())
                    self.assertEqual((ROOT / 'LICENSE').read_bytes(), (target / 'LICENSE').read_bytes())
                    self.assertFalse((target / 'tests').exists())
                    self.assertFalse((target / 'evals').exists())
                    self.assertFalse(list(target.rglob('test_*.py')))
                    self.assertFalse(list(target.rglob('validate_semantic_evals.py')))
                    self.assertFalse(list(target.rglob('verify_skill_installation.py')))
                    self.assertFalse((target / 'skills').exists())
                    if (ROOT / 'skills' / name / 'scripts').is_dir():
                        self.assertTrue((target / 'scripts').is_dir())
                    for path in target.rglob('*.md'):
                        validator.validate_links(path, target)
                    manifest = json.loads((target / 'installation-manifest.json').read_text())
                    self.assertIn('SKILL.md', manifest)

    def test_existing_destination_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            (target / 'SKILL.md').write_text('personal changes')
            with self.assertRaisesRegex(ValueError, 'must not exist'):
                installer.install(ROOT, next(iter(discover_skills(ROOT))), target)
            self.assertEqual('personal changes', (target / 'SKILL.md').read_text())

    def test_destination_cannot_be_inside_repository(self):
        with self.assertRaisesRegex(ValueError, 'outside'):
            installer.install(ROOT, next(iter(discover_skills(ROOT))), ROOT / 'not-created-installation')
        self.assertFalse((ROOT / 'not-created-installation').exists())

    def test_new_skill_is_discovered_without_editing_a_registry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            folder = root / "skills/new-skill"
            folder.mkdir(parents=True)
            (folder / "SKILL.md").write_text("example")
            (folder / "README.md").write_text("[guide](evals/README.md)")
            (root / "LICENSE").write_text("license")
            self.assertEqual({"new-skill": folder}, discover_skills(root))
            target = Path(temporary) / "installed"
            installer.install(root, "new-skill", target)
            self.assertIn("blob/main/skills/new-skill/evals/README.md", (target / "README.md").read_text())
            with self.assertRaisesRegex(ValueError, "Unknown skill"):
                installer.install(root, "../new-skill", target)

    def test_incomplete_or_invalid_skill_directory_cannot_be_silently_skipped(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            folder = root / "skills/incomplete"
            folder.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "Missing SKILL.md"):
                discover_skills(root)
            folder.rename(root / "skills/Bad_Name")
            with self.assertRaisesRegex(ValueError, "Invalid skill name"):
                discover_skills(root)

    def test_missing_yaml_reports_install_command(self):
        result = subprocess.run([sys.executable, '-S', str(ROOT / 'tools/validate_repository.py')],
                                capture_output=True, text=True)
        self.assertNotEqual(0, result.returncode)
        self.assertIn('pip install -r requirements-dev.txt', result.stderr)
        self.assertNotIn('Traceback', result.stderr)


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.coverage = {'case_ids': ['a', 'b'], 'groups': ['baseline', 'candidate', 'without-skill']}
        self.report = {'cases_run': 1, 'not_run': ['b'], 'runs': [
            {'run_id': str(i), 'case_id': 'a', 'group': group}
            for i, group in enumerate(self.coverage['groups'])]}

    def test_explicit_not_run_and_complete_group_results_pass(self):
        validator.validate_run_coverage(self.report, self.coverage)

    def test_omissions_duplicates_unknowns_and_false_totals_fail(self):
        mutations = [lambda r: r['runs'].pop(),
                     lambda r: r['runs'].append(dict(r['runs'][0])),
                     lambda r: r.update(not_run=['a', 'b']),
                     lambda r: r.update(not_run=[]),
                     lambda r: r.update(not_run=['unknown']),
                     lambda r: r.update(not_run=1),
                     lambda r: r['runs'][0].update(group='unknown'),
                     lambda r: r.update(cases_run=2)]
        for mutation in mutations:
            report = copy.deepcopy(self.report)
            mutation(report)
            with self.subTest(report=report), self.assertRaises(ValueError):
                validator.validate_run_coverage(report, self.coverage)


if __name__ == '__main__':
    unittest.main()
