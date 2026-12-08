import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prepare = load("prepare_eval")
validate = load("validate_repository")


class BundleTests(unittest.TestCase):
    def test_only_runtime_and_inputs_are_copied_without_answers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "input.txt").write_text("evidence", encoding="utf-8")
            for file in ("SKILL.md", "references/details.md", "scripts/check.py", "agents/openai.yaml",
                         "evals/answers.json", "tests/test_check.py", "scripts/__pycache__/check.pyc"):
                path = root / "example" / file
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(file, encoding="utf-8")
            case = {"id": "sample", "skill": "example", "prompt": "Review evidence", "input_files": ["input.txt"]}
            with patch.object(prepare, "ROOT", root):
                result = prepare.prepare(case, root, root / "run", True)
                prepare.prepare(case, root, root / "no-skill", False)
            self.assertEqual(5, len(result["files"]))
            self.assertTrue((root / "run/skills/example/references/details.md").is_file())
            self.assertFalse((root / "run/skills/example/evals").exists())
            self.assertFalse((root / "run/skills/example/tests").exists())
            self.assertFalse((root / "no-skill/skills").exists())
            self.assertEqual("evidence", (root / "run/inputs/input.txt").read_text())

    def test_existing_output_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            (output / "response.md").write_text("prior answer")
            with self.assertRaisesRegex(ValueError, "must not exist"):
                prepare.prepare({}, output, output, False)
            self.assertEqual("prior answer", (output / "response.md").read_text())

    def test_inputs_cannot_escape_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "secret.txt").write_text("outside")
            (root / "inputs").mkdir()
            with self.assertRaises(ValueError):
                prepare.contained_file(root / "inputs", "../secret.txt")
            with self.assertRaises(ValueError):
                prepare.contained_file(root, str(root / "secret.txt"))


class ValidationTests(unittest.TestCase):
    def test_transcript_rejects_double_crlf_and_checks_content_across_platforms(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "response.md"
            report = root / "results.json"
            report.write_text(json.dumps({"runs": [{"output": "response.md",
                "exported_response_sha256": hashlib.sha256(b"answer\n").hexdigest()}]}))
            output.write_bytes(b"answer\r\n")
            validate.validate_transcripts(report)
            output.write_bytes(b"answer\n")
            validate.validate_transcripts(report)
            output.write_bytes(b"answer\r\r\n")
            with self.assertRaisesRegex(ValueError, "duplicated CRLF"):
                validate.validate_transcripts(report)
            output.write_bytes(b"answer\n\n")
            with self.assertRaisesRegex(ValueError, "extra blank lines at EOF"):
                validate.validate_transcripts(report)
            output.write_bytes(b"changed\n")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                validate.validate_transcripts(report)

    def test_links_skip_code_examples_and_external_urls_but_detect_missing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            doc = root / "README.md"
            doc.write_text('[web](https://example.com)\n```md\n[example](missing.md)\n```\n', encoding="utf-8")
            validate.validate_links(doc, root)
            doc.write_text('[broken](missing.md)', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "broken local link"):
                validate.validate_links(doc, root)

    def test_rubric_cannot_silently_omit_a_case(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "input.txt").write_text("example")
            case = {"id": "sample", "skill": "code-change-review", "prompt": "Review", "input_files": ["input.txt"]}
            catalog = root / "cases.json"
            catalog.write_text(json.dumps({"schema_version": 1, "cases": [case]}))
            rubric = root / "rubric.json"
            rubric.write_text("{}")
            with self.assertRaisesRegex(ValueError, "IDs differ"):
                validate.validate_cases(catalog, root, rubric)

    def test_skill_metadata_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "example"
            root.mkdir()
            (root / "SKILL.md").write_text('---\nname: wrong\ndescription: Valid description\n---\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid name"):
                validate.validate_skill(root)


if __name__ == "__main__":
    unittest.main()
