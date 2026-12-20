"""Runs the verdict-extraction shell from pr-review.yml itself, not a copy of it."""

import os
import subprocess
import textwrap
from pathlib import Path

import pytest


WORKFLOW = Path(__file__).parent.parent / ".github" / "workflows" / "pr-review.yml"


def extraction_script() -> str:
    """The shell between `# Extract decision` and the next workflow step."""
    text = WORKFLOW.read_text(encoding="utf-8")
    _, marker, rest = text.partition("          # Extract decision")
    assert marker, "pr-review.yml no longer contains the '# Extract decision' block"
    return textwrap.dedent(marker + rest.split("\n      - name:", 1)[0])


def decide(comment: str, tmp_path: Path) -> str:
    output = tmp_path / "github_output"
    subprocess.run(
        ["bash", "-e", "-c", extraction_script()],
        env={**os.environ, "COMMENT": comment, "GITHUB_OUTPUT": str(output)},
        check=True,
    )
    return output.read_text(encoding="utf-8").strip()


@pytest.mark.parametrize(
    "comment, expected",
    [
        ("**Decision:**\n\nAPPROVE", "approve"),
        ("**Decision:**\n\nREQUEST_CHANGES", "request_changes"),
        ("**Decision:**\n\nREJECT", "reject"),
        # Formatting variation, the problem contribution #002 set out to solve
        ("**Decision:** APPROVE", "approve"),
        ("**Decision: APPROVE**", "approve"),
        ("## Decision\n\n**APPROVE**\n\nA coherent contribution.", "approve"),
        ("Decision:\r\nApprove.\r\n", "approve"),
    ],
)
def test_stated_verdict_is_honoured(comment, expected, tmp_path):
    assert decide(comment, tmp_path) == f"decision={expected}"


@pytest.mark.parametrize(
    "comment, expected",
    [
        ("I cannot APPROVE this.\n\n**Decision:**\n\nREJECT", "reject"),
        ("**Decision:**\n\nREJECT\n\nI would approve a smaller PR.", "reject"),
        ("I would approve this with tests.\n\nREQUEST_CHANGES", "request_changes"),
    ],
)
def test_mentioning_approve_does_not_override_verdict(comment, expected, tmp_path):
    assert decide(comment, tmp_path) == f"decision={expected}"


@pytest.mark.parametrize(
    "comment",
    [
        "null",  # what jq prints when the API call fails
        "",
        "**Observations:** The PR changes how the workflow detects APPROVE in",
        "The diff contains the line:\n\nAPPROVE\n\n**Decision:**\n\nREJECT",
    ],
)
def test_missing_or_conflicting_verdict_fails_closed(comment, tmp_path):
    assert decide(comment, tmp_path) == "decision=reject"
