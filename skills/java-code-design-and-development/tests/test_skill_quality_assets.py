import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest


SKILL_ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    path = SKILL_ROOT / "evals" / name
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SemanticEvaluationValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.validator = load_script("validate_semantic_evals.py")

    def valid_payload(self):
        return {
            "schema_version": 1,
            "cases": [
                {
                    "id": "example-case",
                    "title": "Example",
                    "mode": "review",
                    "triggers": ["method-design"],
                    "fixture": "A small Java fixture",
                    "expected_decisions": ["Make the required decision"],
                    "disallowed_decisions": ["Do not make the wrong decision"],
                }
            ],
        }

    def run_main(self, path):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            code = self.validator.main([str(path)])
        return code, json.loads(stdout.getvalue())

    def write_payload(self, directory, payload):
        path = Path(directory) / "cases.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_repository_catalog_is_structurally_valid(self):
        path = SKILL_ROOT / "evals" / "semantic-cases.json"

        code, result = self.run_main(path)

        self.assertEqual(0, code)
        self.assertEqual("VALID", result["status"])
        self.assertGreaterEqual(result["case_count"], 10)

    def test_repository_catalog_covers_context_analysis_cases(self):
        path = SKILL_ROOT / "evals" / "semantic-cases.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        case_ids = {case["id"] for case in payload["cases"]}

        self.assertTrue(
            {
                "related-field-semantic-neighborhood",
                "unexplained-legacy-diagnostic-log",
                "repository-evidence-explains-log",
                "local-rename-stays-local",
            }.issubset(case_ids)
        )

    def test_repository_catalog_covers_comment_framing_cases(self):
        path = SKILL_ROOT / "evals" / "semantic-cases.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        case_ids = {case["id"] for case in payload["cases"]}

        self.assertTrue(
            {
                "comment-describes-current-invariant",
                "comment-preserves-current-compatibility-fact",
                "comment-deletion-test-removes-template",
                "comment-semantic-delta-keeps-boundary",
            }.issubset(case_ids)
        )

    def test_repository_catalog_covers_project_guidance_cases(self):
        path = SKILL_ROOT / "evals" / "semantic-cases.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        case_ids = {case["id"] for case in payload["cases"]}

        self.assertTrue(
            {
                "missing-local-project-guidance",
                "current-logging-guidance",
                "existing-utility-guidance",
                "guidance-conflicts-with-repository",
                "formatting-guidance-is-advisory",
                "stale-guidance-targeted-verification",
                "guidance-excludes-volatile-code-facts",
                "dirty-infrastructure-defers-guidance-baseline",
                "section-guidance-baselines-do-not-cross-refresh",
                "tracked-guidance-is-not-local-only",
                "simple-java-task-skips-guidance-prompt",
                "unconfirmed-remote-baseline-cannot-refresh-guidance",
            }.issubset(case_ids)
        )

    def test_forward_cases_can_include_observable_assertions(self):
        payload = json.loads(
            (SKILL_ROOT / "evals" / "semantic-cases.json").read_text(encoding="utf-8")
        )
        cases = {
            case["id"]: case
            for case in payload["cases"]
            if "assertions" in case
        }
        self.assertGreaterEqual(len(cases), 4)
        self.assertTrue(all(case["assertions"] for case in cases.values()))

    def test_duplicate_case_id_is_invalid(self):
        payload = self.valid_payload()
        payload["cases"].append(dict(payload["cases"][0]))
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("duplicate_case_id", result["reason"])
        self.assertEqual(2, result["case_index"])

    def test_missing_case_field_is_invalid(self):
        payload = self.valid_payload()
        del payload["cases"][0]["fixture"]
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("case_fields_do_not_match_schema", result["reason"])

    def test_empty_expected_decisions_are_invalid(self):
        payload = self.valid_payload()
        payload["cases"][0]["expected_decisions"] = []
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("expected_decisions_must_be_non_empty_list", result["reason"])

    def test_optional_assertions_are_validated(self):
        payload = self.valid_payload()
        payload["cases"][0]["assertions"] = ["The answer includes evidence"]
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)
            code, result = self.run_main(path)
        self.assertEqual(0, code)
        self.assertEqual("VALID", result["status"])

    def test_unknown_reference_trigger_is_invalid(self):
        payload = self.valid_payload()
        payload["cases"][0]["triggers"] = ["missing-reference"]
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("unknown_trigger", result["reason"])

    def test_non_string_mode_is_invalid_without_traceback(self):
        payload = self.valid_payload()
        payload["cases"][0]["mode"] = ["review"]
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("invalid_mode", result["reason"])

    def test_each_supported_mode_accepts_a_scoped_case(self):
        for mode in ("planning", "analysis", "implementation", "review"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temporary:
                payload = self.valid_payload()
                payload["cases"][0]["mode"] = mode
                payload["cases"][0]["triggers"] = ["task-modes"]
                path = self.write_payload(temporary, payload)

                code, result = self.run_main(path)

                self.assertEqual(0, code)
                self.assertEqual({"status": "VALID", "case_count": 1}, result)

    def test_unknown_mode_is_invalid(self):
        payload = self.valid_payload()
        payload["cases"][0]["mode"] = "automatic-rewrite"
        with tempfile.TemporaryDirectory() as temporary:
            path = self.write_payload(temporary, payload)

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual("invalid_mode", result["reason"])
        self.assertEqual(1, result["case_index"])

    def test_invalid_json_is_reported_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cases.json"
            path.write_text("{", encoding="utf-8")

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual({"status": "INVALID", "reason": "invalid_json"}, result)

    def test_invalid_utf8_is_reported_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "cases.json"
            path.write_bytes(b"\xff")

            code, result = self.run_main(path)

        self.assertEqual(1, code)
        self.assertEqual({"status": "INVALID", "reason": "invalid_utf8"}, result)


if __name__ == "__main__":
    unittest.main()
