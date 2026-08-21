import ast
import re

from models.schemas import CodeLanguage, ReviewFile, StaticFinding


SECRET_PATTERNS = (
    re.compile(r"(?i)(api[_-]?key|password|secret|token)\s*=\s*['\"][^'\"]+['\"]"),
    re.compile(r"(?i)aws[_-]?secret[_-]?access[_-]?key"),
)


def run_static_checks(
    files: list[ReviewFile],
    languages: dict[str, CodeLanguage],
) -> list[StaticFinding]:
    findings: list[StaticFinding] = []

    for file in files:
        language = languages.get(file.path, CodeLanguage.UNKNOWN)
        findings.extend(_check_secrets(file))
        if language == CodeLanguage.PYTHON:
            findings.extend(_check_python(file))
        elif language in {CodeLanguage.SQL, CodeLanguage.DBT, CodeLanguage.SNOWFLAKE}:
            findings.extend(_check_sql(file, language))

    return findings


def has_hard_errors(findings: list[StaticFinding]) -> bool:
    return any(finding.severity.value == "error" for finding in findings)


def _check_secrets(file: ReviewFile) -> list[StaticFinding]:
    findings: list[StaticFinding] = []
    for line_number, line in enumerate(file.content.splitlines(), start=1):
        for pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(
                    StaticFinding(
                        file=file.path,
                        line=line_number,
                        severity="error",
                        message="Potential secret or credential found in code",
                        category="security",
                    )
                )
    return findings


def _check_python(file: ReviewFile) -> list[StaticFinding]:
    findings: list[StaticFinding] = []
    try:
        ast.parse(file.content)
    except SyntaxError as exc:
        findings.append(
            StaticFinding(
                file=file.path,
                line=exc.lineno,
                severity="error",
                message=f"Python syntax error: {exc.msg}",
                category="syntax",
            )
        )

    for line_number, line in enumerate(file.content.splitlines(), start=1):
        if "eval(" in line:
            findings.append(
                StaticFinding(
                    file=file.path,
                    line=line_number,
                    severity="warning",
                    message="Use of eval() is a security risk",
                    category="security",
                )
            )
        if line.strip().startswith("import *"):
            findings.append(
                StaticFinding(
                    file=file.path,
                    line=line_number,
                    severity="warning",
                    message="Wildcard imports reduce code clarity",
                    category="style",
                )
            )

    return findings


def _check_sql(file: ReviewFile, language: CodeLanguage) -> list[StaticFinding]:
    findings: list[StaticFinding] = []
    lowered = file.content.lower()

    try:
        import sqlglot
        from sqlglot.errors import ParseError

        sqlglot.parse(file.content, read="snowflake")
    except ParseError as exc:
        findings.append(
            StaticFinding(
                file=file.path,
                severity="error",
                message=f"SQL parse error: {exc}",
                category="syntax",
            )
        )
    except Exception:
        pass

    if "select *" in lowered:
        findings.append(
            StaticFinding(
                file=file.path,
                severity="warning",
                message="SELECT * can cause performance and schema drift issues",
                category="performance",
            )
        )

    if language == CodeLanguage.DBT and "ref(" not in lowered and "source(" not in lowered:
        if "select " in lowered:
            findings.append(
                StaticFinding(
                    file=file.path,
                    severity="warning",
                    message="dbt model does not reference ref() or source()",
                    category="dbt",
                )
            )

    if language == CodeLanguage.SNOWFLAKE and "warehouse" not in lowered:
        findings.append(
            StaticFinding(
                file=file.path,
                severity="info",
                message="Snowflake script does not specify warehouse context",
                category="snowflake",
            )
        )

    return findings
