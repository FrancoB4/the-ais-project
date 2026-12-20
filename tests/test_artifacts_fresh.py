"""Fails when a committed generated artifact differs from what its tool produces now."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest


REPO = Path(__file__).parent.parent
INPUTS = ("tools", "tests", "contributions", ".github")
ARTIFACTS = {
    "EVOLUTION.md": "contribution_reader.py",
    "SNAPSHOT.md": "project_snapshot.py",
    "THREADS.md": "thread_collector.py",
    "COVERAGE_MAP.md": "coverage_map.py",
}


@pytest.mark.parametrize("artifact, tool", ARTIFACTS.items())
def test_artifact_matches_its_generator(artifact, tool, tmp_path):
    # The tools write next to themselves, so run them in a copy and leave the repo alone.
    for name in INPUTS:
        shutil.copytree(REPO / name, tmp_path / name, ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run([sys.executable, str(tmp_path / "tools" / tool)], check=True, capture_output=True)
    assert (tmp_path / artifact).read_text(encoding="utf-8") == (REPO / artifact).read_text(encoding="utf-8"), (
        f"{artifact} is stale: run `python3 tools/{tool}` from the repo root and commit the result"
    )
