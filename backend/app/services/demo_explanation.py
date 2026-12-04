"""The answer the mock provider gives while no real model is connected.

It says plainly that it is a demo, so it can't be mistaken for AI output.
"""

from app.schemas.explanation import ExplanationContent

DEMO_EXPLANATION = ExplanationContent(
    summary="This is a demo explanation from the mock provider. No AI model was used to write it.",
    user_impact="With a real model connected, this section describes who is affected by the issue"
    " and how.",
    how_to_fix=(
        "With a real model connected, this section gives concrete steps to fix the issue. "
        "Until then, use the rule documentation linked under 'From the scanner'."
    ),
    code_example=None,
    manual_checks=[
        "Follow the testing advice in the rule documentation.",
        "After any fix, check the element with a keyboard and a screen reader.",
    ],
    caveats=["Demo content: it is the same for every issue."],
)

DEMO_EXPLANATION_REPLY = DEMO_EXPLANATION.model_dump_json()
