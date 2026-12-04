from app.prompts.explanation import MAX_HTML_CHARS, SYSTEM_PROMPT, build_user_message
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent


def test_system_prompt_describes_every_field_of_the_form():
    for field_name in ExplanationContent.model_fields:
        assert field_name in SYSTEM_PROMPT


def test_issue_data_is_fenced_and_includes_the_evidence(sample_issue: Issue):
    message = build_user_message(sample_issue)

    assert message.index("<issue_data>") < message.index("img") < message.index("</issue_data>")
    assert sample_issue.rule_id in message


def test_only_needed_fields_are_sent(sample_issue: Issue):
    message = build_user_message(sample_issue)

    assert sample_issue.id not in message
    assert str(sample_issue.help_url) not in message


def test_long_html_is_truncated(sample_issue: Issue):
    huge_html = "<div>" + "x" * 10_000 + "</div>"
    issue = sample_issue.model_copy(
        update={"evidence": sample_issue.evidence.model_copy(update={"html": huge_html})}
    )

    message = build_user_message(issue)

    assert "[truncated]" in message
    assert len(message) < MAX_HTML_CHARS + 2000
