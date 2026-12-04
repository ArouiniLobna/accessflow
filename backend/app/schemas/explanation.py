"""The shape of an AI explanation of an accessibility issue.

The JSON Schema generated from this model is included in the prompt, so the
prompt and the validator always describe the same form.
"""

from typing import Annotated

from pydantic import BaseModel, Field

ListItem = Annotated[str, Field(min_length=1, max_length=300)]


class ExplanationContent(BaseModel):
    summary: str = Field(
        min_length=1,
        max_length=500,
        description="what the problem is, in one or two plain sentences.",
    )
    user_impact: str = Field(
        min_length=1,
        max_length=800,
        description="who is affected by this problem and how they experience it",
    )
    how_to_fix: str = Field(
        min_length=1,
        max_length=1200,
        description="concrete steps s front end developer should take to fix it.",
    )
    code_example: str | None = Field(
        min_length=1,
        max_length=1500,
        description="a short corrected code snippet, or null if an example wouldn't help",
    )
    manual_checks: list[ListItem] = Field(
        min_length=1,
        max_length=6,
        description="Steps a person should take to confirm the fix by hand.",
    )
    caveats: list[ListItem] = Field(
        default_factory=list,
        max_length=4,
        description="Anything uncertain, or situations where the fix might not apply.",
    )


class ExplanationResponse(BaseModel):
    issue_id: str
    content: ExplanationContent
    model: str
    is_mock: bool
    prompt_version: str
    from_cache: bool
