import logging
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.audits import get_sample_audit_path
from app.api.dependencies import get_explanation_cache, get_llm_provider
from app.core.config import Settings, get_settings
from app.providers.base import LLMProvider, LLMProviderError
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationResponse
from app.services.explanation_cache import ExplanationCache
from app.services.explanations import ExplanationFormatError, get_explanation
from app.services.sample_audits import SampleAuditUnavailableError, load_sample_audit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/issues", tags=["explanations"])


def find_sample_issue(issue_id: str, path: Path) -> Issue:
    try:
        audit = load_sample_audit(path)
    except SampleAuditUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Sample audit data is unavailable.",
        ) from error

    for issue in audit.issues:
        if issue.id == issue_id:
            return issue

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found.")


@router.post("/{issue_id}/explanation", response_model=ExplanationResponse)
async def explain_issue_endpoint(
    issue_id: str,
    audit_path: Annotated[Path, Depends(get_sample_audit_path)],
    settings: Annotated[Settings, Depends(get_settings)],
    provider: Annotated[LLMProvider, Depends(get_llm_provider)],
    cache: Annotated[ExplanationCache, Depends(get_explanation_cache)],
) -> ExplanationResponse:
    issue = find_sample_issue(issue_id, audit_path)

    try:
        outcome = await get_explanation(
            issue,
            provider=provider,
            provider_name=settings.llm_provider,
            cache=cache,
            timeout_seconds=settings.llm_timeout_seconds,
            retry_delay_seconds=settings.llm_retry_delay_seconds,
        )
    except LLMProviderError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI service isn't available right now. Please try again in a moment.",
        ) from error
    except ExplanationFormatError as error:
        logger.warning("Unusable explanation for issue %s: %s", issue_id, error)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service returned an answer that couldn't be used. Please try again.",
        ) from error

    result = outcome.result
    return ExplanationResponse(
        issue_id=issue.id,
        content=result.content,
        model=result.model,
        is_mock=result.model == "mock",
        prompt_version=result.prompt_version,
        from_cache=outcome.from_cache,
    )
