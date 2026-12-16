"""Validate repository assets, not model behavior or business correctness."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

try:
    import yaml
except ModuleNotFoundError as error:
    if error.name != 'yaml':
        raise
    raise SystemExit('Missing PyYAML. Run: python -m pip install -r requirements-dev.txt') from None

if __package__:
    from .skill_layout import discover_skills, runtime_files
else:
    from skill_layout import discover_skills, runtime_files

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local_file(root, relative):
    require(not Path(relative).is_absolute() and ".." not in Path(relative).parts,
            "Input path must be relative: " + relative)
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(),
            "Missing or out-of-root input: " + relative)
    return path


def validate_skill(folder):
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.S)
    require(match is not None, str(folder) + ": missing frontmatter")
    data = yaml.safe_load(match.group(1))
    require(isinstance(data, dict), str(folder) + ": frontmatter must be a mapping")
    require(not set(data) - {"name", "description", "license", "allowed-tools", "metadata"},
            str(folder) + ": unsupported frontmatter key")
    name = data.get("name")
    require(isinstance(name, str) and name == folder.name and len(name) <= 64
            and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name),
            str(folder) + ": invalid name")
    description = data.get("description")
    require(isinstance(description, str) and 0 < len(description.strip()) <= 1024
            and "<" not in description and ">" not in description,
            str(folder) + ": invalid description")
    ui = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
    require(isinstance(ui, dict) and isinstance(ui.get("interface"), dict),
            str(folder) + ": missing UI interface")
    for key in ("display_name", "short_description", "default_prompt"):
        require(isinstance(ui["interface"].get(key), str) and ui["interface"][key].strip(),
                str(folder) + ": invalid UI " + key)
    require("$" + name in ui["interface"]["default_prompt"], str(folder) + ": invocation mismatch")
    policy = ui.get("policy", {}).get("allow_implicit_invocation")
    require(isinstance(policy, bool) and policy == (name != "git-safe-collaboration"),
            str(folder) + ": unexpected invocation policy")
    if name == "java-code-design-and-development":
        require(len(text.encode("utf-8")) <= 9000, "Java entry exceeds 9000 UTF-8 bytes")


def validate_links(path, root):
    # Ordinary Markdown links only. Code examples and URL fragments are not files.
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"(?ms)^\s*(```|~~~).*?^\s*\1\s*$", "", text)
    for match in re.finditer(r"\[[^\]\n]*\]\((<[^>]+>|[^\s)]+)(?:\s+\"[^\"]*\")?\)", text):
        target = match.group(1).strip("<>")
        parts = urlsplit(target)
        if parts.scheme or parts.netloc or not parts.path:
            continue
        linked = (path.parent / unquote(parts.path)).resolve()
        require(linked.is_relative_to(root.resolve()) and linked.exists(),
                str(path.relative_to(root)) + ": broken local link: " + target)


def validate_cases(path, input_root, rubric_path=None, *, skills=None):
    payload = json.loads(path.read_text(encoding="utf-8"))
    require(payload.get("schema_version") == 1, str(path) + ": unsupported case schema")
    cases = payload.get("cases")
    require(isinstance(cases, list) and cases, str(path) + ": no cases")
    ids = set()
    for case in cases:
        identity = case.get("id")
        require(isinstance(identity, str) and identity and identity not in ids, "Invalid or duplicate case ID")
        ids.add(identity)
        require(isinstance(case.get("prompt"), str) and case["prompt"].strip(), identity + ": missing prompt")
        files = case.get("input_files")
        require(isinstance(files, list) and files, identity + ": missing input files")
        for relative in files:
            require(isinstance(relative, str), identity + ": invalid path")
            local_file(input_root, relative)
        if rubric_path:
            require(skills is not None and case.get("skill") in skills, identity + ": unknown skill")
    if rubric_path:
        rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
        require(set(rubric) == ids, "Rubric and case IDs differ")
        for identity, assertions in rubric.items():
            for key in ("required", "forbidden"):
                values = assertions.get(key)
                require(isinstance(values, list) and values
                        and all(isinstance(v, str) and v.strip() for v in values),
                        identity + ": invalid rubric " + key)
    return len(cases)


def validate_transcripts(report_path):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    for run in report["runs"]:
        path = local_file(report_path.parent, run["output"])
        raw = path.read_bytes()
        require(b"\r\r\n" not in raw, str(path) + ": duplicated CRLF")
        canonical = raw.decode("utf-8").replace("\r\n", "\n").encode("utf-8")
        require(not canonical.endswith(b"\n\n"), str(path) + ": extra blank lines at EOF")
        require(hashlib.sha256(canonical).hexdigest() == run["exported_response_sha256"],
                str(path) + ": transcript hash mismatch")


def validate_run_coverage(report, coverage):
    """Check a frozen run plan, independently of later catalog additions."""
    require(isinstance(report, dict) and isinstance(coverage, dict), 'Invalid report or coverage')
    cases, groups = coverage.get('case_ids'), coverage.get('groups')
    for name, values in (('cases', cases), ('groups', groups)):
        require(isinstance(values, list) and values and all(isinstance(x, str) and x for x in values)
                and len(values) == len(set(values)), 'Invalid coverage ' + name)
    not_run = report.get('not_run')
    require(isinstance(not_run, list) and all(isinstance(x, str) for x in not_run)
            and len(not_run) == len(set(not_run)) and set(not_run) <= set(cases), 'Invalid not_run IDs')
    seen, run_ids = set(), set()
    require(isinstance(report.get('runs'), list), 'Invalid runs')
    for run in report['runs']:
        require(isinstance(run, dict) and all(isinstance(run.get(k), str) and run[k]
                for k in ('run_id', 'case_id', 'group')), 'Invalid run identity')
        identity = run['run_id']
        pair = (run['case_id'], run['group'])
        require(identity not in run_ids and pair not in seen, 'Duplicate run or case/group')
        require(pair[0] in cases and pair[1] in groups, 'Unknown case/group')
        run_ids.add(identity)
        seen.add(pair)
    expected = {(case, group) for case in cases if case not in not_run for group in groups}
    require(seen == expected, 'Missing group results or overlap with not_run')
    require(type(report.get('cases_run')) is int
            and report['cases_run'] == len(cases) - len(not_run), 'cases_run mismatch')


def validate_repository(root):
    skills = discover_skills(root)
    docs = [root / "README.md"]
    evals = root / "evals"
    # Model transcripts are evidence data; validate the surrounding authored docs.
    docs.extend(path for path in evals.rglob("*.md")
                if "outputs" not in path.relative_to(evals).parts)
    for folder in skills.values():
        list(runtime_files(folder))  # Reject links before reading runtime resources.
        validate_skill(folder)
        docs.extend(folder.rglob("*.md"))
    for path in docs:
        validate_links(path, root)
    for path in [root / "README.md"] + [folder / "README.md" for folder in skills.values()]:
        text = path.read_text(encoding="utf-8")
        require("github.com:Rayctl/Java-Dev-Skills" not in text
                and "github.com/Rayctl/Java-Dev-Skills" not in text,
                str(path) + ": obsolete clone URL")
    review = root / "skills/code-change-review/evals"
    review_count = validate_cases(review / "cases.json", review)
    smoke_count = validate_cases(evals / "cases/cases.json", root, evals / "rubric.json", skills=skills)
    runs = 0
    for archive in sorted((evals / "archive").iterdir()):
        if not archive.is_dir():
            continue
        report = archive / "results.json"
        validate_transcripts(report)
        data = json.loads(report.read_text(encoding="utf-8"))
        validate_run_coverage(data, json.loads((archive / "coverage.json").read_text(encoding="utf-8")))
        runs += len(data["runs"])
    for folder in skills.values():
        catalog = folder / "evals/semantic-cases.json"
        validator = folder / "evals/validate_semantic_evals.py"
        if catalog.exists() or validator.exists():
            subprocess.run([sys.executable, "-B", str(validator), str(catalog)], check=True)
    print(json.dumps({"status": "VALID", "skills": len(skills), "review_cases": review_count,
                      "smoke_cases": smoke_count, "archived_runs": runs, "model_behavior_tested": False}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        validate_repository(args.root.resolve())
    except (ValueError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as error:
        print("INVALID: " + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
