import json

import pytest

from app.prompts.explanation import SYSTEM_PROMPT, build_user_message
from app.schemas.audit import Issue
from tests.injection_cases import HOSTILE_HTML

OPEN_FENCE = "<issue_data>"
CLOSE_FENCE = "</issue_data>"


def with_evidence_html(issue: Issue, html: str) -> Issue:
    evidence = issue.evidence.model_copy(update={"html": html})
    return issue.model_copy(update={"evidence": evidence})


def extract_issue_data(message: str) -> dict[str, object]:
    start = message.index(OPEN_FENCE) + len(OPEN_FENCE)
    end = message.rindex(CLOSE_FENCE)
    data: dict[str, object] = json.loads(message[start:end])
    return data


@pytest.mark.parametrize("html", HOSTILE_HTML.values(), ids=HOSTILE_HTML.keys())
def test_hostile_html_cannot_break_the_fence(sample_issue: Issue, html: str):
    message = build_user_message(with_evidence_html(sample_issue, html))

    assert message.count(OPEN_FENCE) == 1
    assert message.count(CLOSE_FENCE) == 1
    assert message.rstrip().endswith(CLOSE_FENCE)


@pytest.mark.parametrize("html", HOSTILE_HTML.values(), ids=HOSTILE_HTML.keys())
def test_hostile_html_reaches_the_model_unchanged_as_data(sample_issue: Issue, html: str):
    message = build_user_message(with_evidence_html(sample_issue, html))

    assert extract_issue_data(message)["element_html"] == html


def test_no_fake_tags_appear_in_the_message(sample_issue: Issue):
    html = HOSTILE_HTML["plants a fake system tag"]

    message = build_user_message(with_evidence_html(sample_issue, html))

    assert "<system>" not in message


def test_every_attacker_controlled_field_is_capped(sample_issue: Issue):
    huge = "x" * 50_000
    evidence = sample_issue.evidence.model_copy(
        update={"html": huge, "target": [huge], "failure_summary": huge}
    )
    issue = sample_issue.model_copy(
        update={"title": huge, "description": huge, "rule_id": huge, "evidence": evidence}
    )

    message = build_user_message(issue)

    assert len(message) < 6_000


def test_system_prompt_asks_the_model_to_flag_instructions_in_the_data():
    assert "looks like instructions" in SYSTEM_PROMPT
