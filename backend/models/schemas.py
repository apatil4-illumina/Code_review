from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class CodeLanguage(str, Enum):
    PYTHON = "python"
    SQL = "sql"
    DBT = "dbt"
    SNOWFLAKE = "snowflake"
    UNKNOWN = "unknown"


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ReviewFile(BaseModel):
    path: str
    content: str


class ReviewRequest(BaseModel):
    code: str | None = None
    files: list[ReviewFile] | None = None
    pr_title: str | None = None
    pr_description: str | None = None


class StaticFinding(BaseModel):
    file: str
    line: int | None = None
    severity: Severity
    message: str
    category: str


class LineageNode(BaseModel):
    id: str
    label: str
    node_type: str


class LineageEdge(BaseModel):
    source: str
    target: str
    edge_type: str


class LineageGraph(BaseModel):
    nodes: list[LineageNode] = Field(default_factory=list)
    edges: list[LineageEdge] = Field(default_factory=list)
    runtime_impact_score: float = 0.0


class ReviewFinding(BaseModel):
    file: str
    line: int | None = None
    severity: Severity
    message: str
    suggested_fix: str | None = None
    category: str = "general"
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)


class ValidationSummary(BaseModel):
    total_generated: int = 0
    total_validated: int = 0
    removed_as_false_positive: int = 0
    overall_confidence: float = 0.0
    validator_notes: str = ""


class ReviewResponse(BaseModel):
    detected_languages: list[CodeLanguage]
    static_findings: list[StaticFinding]
    lineage: LineageGraph
    findings: list[ReviewFinding]
    report: str
    skipped_org_standards: bool
    validation: ValidationSummary | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
