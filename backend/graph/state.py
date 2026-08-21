from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages

from models.schemas import (
    CodeLanguage,
    LineageGraph,
    ReviewFinding,
    ReviewFile,
    StaticFinding,
    ValidationSummary,
)


class ReviewState(TypedDict, total=False):
    files: list[ReviewFile]
    pr_title: str
    pr_description: str
    languages: dict[str, CodeLanguage]
    detected_languages: list[CodeLanguage]
    artifacts: dict
    static_findings: list[StaticFinding]
    lineage: LineageGraph
    org_standards: dict
    org_standards_text: str
    rag_context: str
    skipped_org_standards: bool
    prompt: str
    draft_findings: list[ReviewFinding]
    draft_report: str
    findings: list[ReviewFinding]
    report: str
    validation: ValidationSummary
    messages: Annotated[list, add_messages]
