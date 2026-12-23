"""Check that Claude and Antigravity get the same instructions unless a difference is recorded."""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

# Claude Code reads skills from the first directory, Antigravity from the second.
SKILL_DIRS = (".claude/skills", ".agents/skills")

# Deliberate differences, each with its reason. An entry that stops being true fails the test.
# Skill name -> why only one agent has it, or why the two copies differ.
RECORDED_SKILLS: dict[str, str] = {}

# Instruction file -> why only one agent loads it, or why it differs from its counterpart.
RECORDED_FILES: dict[str, str] = {
    ".claude/reference/local-conventions.md": (
        "Workflow values, opened by path when a prompt or command names the file. "
        "Rules every agent must follow belong in AGENTS.md."
    ),
}

# Pairs of instruction files that are meant to be identical.
MATCHING_FILES: list[tuple[str, str]] = []

# Where a file that only one agent loads could appear.
SINGLE_AGENT_PATTERNS = (
    "CLAUDE.md",
    "GEMINI.md",
    ".claude/CLAUDE.md",
    ".claude/agents/**/*.md",
    ".claude/commands/**/*.md",
    ".claude/reference/**/*.md",
    ".claude/rules/**/*.md",
    ".agents/rules/**/*.md",
    ".agents/workflows/**/*.md",
)


def read_skills(directory: Path) -> dict[str, dict[str, bytes]]:
    """Return every file in each skill, following a symlink to the skill itself."""
    if not directory.is_dir():
        return {}
    skills: dict[str, dict[str, bytes]] = {}
    for entry in directory.iterdir():
        if entry.is_dir():
            root = entry.resolve()
            skills[entry.name] = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for path in root.rglob("*")
                if path.is_file()
            }
    return skills


def skill_problems(root: Path, recorded: dict[str, str]) -> list[str]:
    """List unrecorded skill differences and stale skill records."""
    first, second = (read_skills(root / directory) for directory in SKILL_DIRS)
    different = {
        name for name in first.keys() | second.keys() if first.get(name) != second.get(name)
    }
    return [
        f"unrecorded skill difference: {name}" for name in sorted(different - recorded.keys())
    ] + [f"stale skill record: {name}" for name in sorted(recorded.keys() - different)]


def file_problems(
    root: Path, recorded: dict[str, str], matching: list[tuple[str, str]]
) -> list[str]:
    """List unrecorded instruction-file differences and stale file records."""
    paired = {name for pair in matching for name in pair}
    different = {
        path.relative_to(root).as_posix()
        for pattern in SINGLE_AGENT_PATTERNS
        for path in root.glob(pattern)
    } - paired
    for pair in matching:
        contents = [
            (root / name).read_bytes() if (root / name).is_file() else None for name in pair
        ]
        if None in contents or contents[0] != contents[1]:
            different.add(pair[0])
    return [
        f"unrecorded file difference: {name}" for name in sorted(different - recorded.keys())
    ] + [f"stale file record: {name}" for name in sorted(recorded.keys() - different)]


# Git for Windows can check a symlink out as a text file, so a linked skill would look different.
@pytest.mark.skipif(sys.platform == "win32", reason="symlinks may be checked out as text files")
def test_repository_instructions_match_or_are_recorded():
    """Every difference between the two agents' instructions is recorded, and no record is stale."""
    problems = skill_problems(REPO_ROOT, RECORDED_SKILLS)
    problems += file_problems(REPO_ROOT, RECORDED_FILES, MATCHING_FILES)
    assert problems == []


def test_skill_differences_are_detected(tmp_path: Path):
    """One-sided, differing and stale skills are reported; matching and recorded ones are not."""
    for directory, name, text in [
        (SKILL_DIRS[0], "same", "a"),
        (SKILL_DIRS[1], "same", "a"),
        (SKILL_DIRS[0], "changed", "a"),
        (SKILL_DIRS[1], "changed", "b"),
        (SKILL_DIRS[0], "one-sided", "a"),
        (SKILL_DIRS[0], "recorded", "a"),
    ]:
        skill = tmp_path / directory / name
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(text)

    assert skill_problems(tmp_path, {"recorded": "why", "same": "why", "gone": "why"}) == [
        "unrecorded skill difference: changed",
        "unrecorded skill difference: one-sided",
        "stale skill record: gone",
        "stale skill record: same",
    ]


def test_file_differences_are_detected(tmp_path: Path):
    """Unrecorded, mismatched and stale instruction files are reported."""
    (tmp_path / "CLAUDE.md").write_text("a")
    assert file_problems(tmp_path, {}, []) == ["unrecorded file difference: CLAUDE.md"]
    assert file_problems(tmp_path, {"CLAUDE.md": "why"}, []) == []
    assert file_problems(tmp_path, {"CLAUDE.md": "why", "GEMINI.md": "why"}, []) == [
        "stale file record: GEMINI.md"
    ]

    pair = [("CLAUDE.md", "GEMINI.md")]
    (tmp_path / "GEMINI.md").write_text("b")
    assert file_problems(tmp_path, {}, pair) == ["unrecorded file difference: CLAUDE.md"]
    (tmp_path / "GEMINI.md").write_text("a")
    assert file_problems(tmp_path, {}, pair) == []
