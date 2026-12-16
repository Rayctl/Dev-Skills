import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import verify_skill_installation


class InstallationVerificationTests(unittest.TestCase):
    verifier = verify_skill_installation

    def create_skill(self, root, files):
        root = Path(root)
        root.mkdir(parents=True, exist_ok=True)
        if "SKILL.md" not in files:
            files = {"SKILL.md": "---\nname: example\n---\n", **files}
        for relative, content in files.items():
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def run_main(self, source, target):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = self.verifier.main(
                ["--source", str(source), "--target", str(target)]
            )
        return code, json.loads(stdout.getvalue())

    def tree_snapshot(self, root):
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in Path(root).rglob("*")
            if path.is_file()
        }

    def test_matching_installation_passes_without_changes(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.create_skill(
                Path(temporary) / "source",
                {"references/rules.md": "rules\n"},
            )
            target = self.create_skill(
                Path(temporary) / "target",
                {"references/rules.md": "rules\n"},
            )
            before_source = self.tree_snapshot(source)
            before_target = self.tree_snapshot(target)

            code, result = self.run_main(source, target)

            self.assertEqual(0, code)
            self.assertEqual("MATCH", result["status"])
            self.assertEqual(before_source, self.tree_snapshot(source))
            self.assertEqual(before_target, self.tree_snapshot(target))

    def test_missing_extra_and_changed_files_are_reported(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.create_skill(
                Path(temporary) / "source",
                {"same.md": "source\n", "missing.md": "missing\n"},
            )
            target = self.create_skill(
                Path(temporary) / "target",
                {"same.md": "target\n", "extra.md": "extra\n"},
            )

            code, result = self.run_main(source, target)

        self.assertEqual(1, code)
        self.assertEqual("DIFF", result["status"])
        self.assertEqual(["missing.md"], result["missing"])
        self.assertEqual(["extra.md"], result["extra"])
        self.assertEqual(["same.md"], result["changed"])

    def test_runtime_cache_files_are_ignored(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = self.create_skill(Path(temporary) / "source", {})
            target = self.create_skill(Path(temporary) / "target", {})
            cache = target / "scripts" / "__pycache__" / "tool.pyc"
            cache.parent.mkdir(parents=True)
            cache.write_bytes(b"runtime cache")

            code, result = self.run_main(source, target)

        self.assertEqual(0, code)
        self.assertEqual("MATCH", result["status"])

    def test_missing_skill_entrypoint_is_an_input_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source"
            source.mkdir()
            target = self.create_skill(Path(temporary) / "target", {})

            code, result = self.run_main(source, target)

        self.assertEqual(2, code)
        self.assertEqual("source_missing_skill_entrypoint", result["reason"])

    def test_directory_enumeration_failure_is_error_not_match(self):
        for aliased_path in (False, True):
            with self.subTest(aliased_path=aliased_path), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                if aliased_path:
                    (root / "alias").mkdir()
                    root = root / "alias" / ".."
                source = self.create_skill(root / "source", {})
                target = self.create_skill(
                    root / "target", {"references/unseen.md": "extra\n"}
                )
                code, result = self.run_main(source, target)
                self.assertEqual(1, code)
                self.assertEqual(["references/unseen.md"], result["extra"])
                original_scandir = os.scandir
                # The verifier resolves roots, including Windows short-name paths.
                denied_directory = (target / "references").resolve()

                def inaccessible_scandir(path):
                    if Path(path).resolve() == denied_directory:
                        raise PermissionError("fixture enumeration denied")
                    return original_scandir(path)

                with patch.object(self.verifier.os, "scandir", side_effect=inaccessible_scandir):
                    code, result = self.run_main(source, target)

                self.assertEqual(2, code)
                self.assertEqual({"status": "ERROR", "reason": "unreadable_directory"}, result)


if __name__ == "__main__":
    unittest.main()
