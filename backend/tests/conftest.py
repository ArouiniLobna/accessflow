from collections.abc import Iterator
from pathlib import Path

import pytest
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent
from app.services.audit_import import audit_from_axe_report
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.axe import AxeReport

FIXTURE_PATH = Path(__file__).parent.parent / "fixtures" / "sample_audit_axe.json"


@pytest.fixture
def sample_axe_report() -> AxeReport:
    raw_json = FIXTURE_PATH.read_text(encoding="utf-8")
    return AxeReport.model_validate_json(raw_json)


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def sample_issue(sample_axe_report: AxeReport) -> Issue:
    return audit_from_axe_report(sample_axe_report).issues[0]


@pytest.fixture
def valid_explanation() -> ExplanationContent:
    return ExplanationContent(
        summary="The logo image has no text alternative.",
        user_impact="Screen reader users hear nothing useful, or the " \
        "file name, instead of the logo.",
        how_to_fix='Add an alt attribute describing the image, or alt="" '
        'if it is purely decorative.',
        code_example='<img src="/logo.png" alt="AccessFlow">',
        manual_checks=["Turn on a screen reader and check what "
        "is announced for the logo."],
        caveats=[],
    )
