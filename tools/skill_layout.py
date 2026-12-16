"""Shared discovery and runtime resource selection for repository tools."""
from pathlib import Path
import re
import stat


def check_plain(path):
    info = path.lstat()
    if path.is_symlink() or getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0):
        raise ValueError(f"Linked paths are not supported: {path}")
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError(f"Expected a regular file or directory: {path}")


def skill_directory(parent, name):
    if not isinstance(name, str) or len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError(f"Invalid skill name: {name}")
    check_plain(parent)
    folder = parent / name
    check_plain(folder)
    entry = folder / "SKILL.md"
    if not entry.is_file():
        raise ValueError(f"Missing SKILL.md: {folder}")
    check_plain(entry)
    return folder


def discover_skills(root: Path):
    parent = root / "skills"
    check_plain(parent)
    folders = {}
    for path in sorted(parent.iterdir()):
        check_plain(path)
        if path.is_dir():
            folders[path.name] = skill_directory(parent, path.name)
    if not folders:
        raise ValueError(f"No skills found in {parent}")
    return folders


def runtime_files(folder):
    """Walk only runtime directories. Reject links before descending."""
    def collect(directory):
        for path in sorted(directory.iterdir()):
            if directory == folder and path.name not in {"SKILL.md", "agents", "assets", "references", "scripts"}:
                continue
            if path.name == "__pycache__" or path.suffix in {".pyc", ".pyo"}:
                continue
            check_plain(path)
            if path.is_dir():
                yield from collect(path)
            elif not (path.name.startswith("test_") and path.suffix == ".py"):
                yield path

    yield from collect(folder)
