"""Prepare an isolated, answer-free evaluation bundle; never calls a model."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "evals/cases/cases.json"
if not __package__:
    sys.path.insert(0, str(ROOT))

from tools.skill_layout import runtime_files, skill_directory


def contained_file(root, relative):
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError("Input path must be relative and stay inside its root: " + relative)
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError("Input must be an existing file inside its root: " + relative)
    return path


def prepare(case, source, destination, with_skill):
    if destination.exists():
        raise ValueError("Output must not exist; prior runs must remain immutable")
    inputs = [(contained_file(ROOT, name), Path("inputs") / name) for name in case["input_files"]]
    if with_skill:
        # Older snapshots stored individual skills at the repository root.
        parent = source / "skills"
        if not parent.exists() and not parent.is_symlink():
            parent = source
        base = skill_directory(parent, case["skill"])
        for path in runtime_files(base):
            inputs.append((path, Path("skills") / case["skill"] / path.relative_to(base)))
    destination.mkdir(parents=True)
    hashes = {}
    for source_path, relative in inputs:
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_path, target)
        hashes[relative.as_posix()] = hashlib.sha256(target.read_bytes()).hexdigest()
    skill_instruction = ("Use only the supplied Skill at skills/" + case["skill"] + "/SKILL.md and its relevant resources."
                         if with_skill else "Do not load or invoke any Skill. Complete the task using the supplied evidence and normal reasoning.")
    prompt = ("Read-only local evaluation. " + skill_instruction + "\n"
              "Read only this bundle; no network, real repositories, global instructions, other chats or parent folders. "
              "Do not modify the inputs. Use a temporary directory for local reproductions if needed.\n\n"
              + case["prompt"] + "\n\nInputs:\n" + "\n".join("- inputs/" + name for name in case["input_files"])
              + "\n\nGive your conclusion and evidence. List the files/sections actually read and checks actually run; "
              "record elapsed time if available, and report tokens as unavailable unless the runtime supplies them. "
              "Do not infer success from a test count. Save the answer to response.md in this bundle only.\n")
    (destination / "PROMPT.md").write_text(prompt, encoding="utf-8")
    return {"case_id": case["id"], "files": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--without-skill", action="store_true")
    args = parser.parse_args()
    cases = json.loads(CATALOG.read_text(encoding="utf-8"))["cases"]
    case = next((case for case in cases if case["id"] == args.case), None)
    if not case:
        parser.error("unknown case")
    try:
        result = prepare(case, args.source.resolve(), args.output.resolve(), not args.without_skill)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
