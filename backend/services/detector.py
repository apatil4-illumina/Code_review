from pathlib import Path

from models.schemas import CodeLanguage, ReviewFile


DBT_MARKERS = ("{{", "ref(", "source(", "config(")
SNOWFLAKE_MARKERS = (
    "create or replace",
    "snowflake",
    "account_usage",
    "warehouse",
    "copy into",
)


def detect_language(path: str, content: str) -> CodeLanguage:
    extension = Path(path).suffix.lower()
    lowered = content.lower()

    if extension in {".py", ".pyw"} or "def " in content or "import " in content:
        return CodeLanguage.PYTHON

    if extension in {".sql", ".ddl"}:
        if any(marker in lowered for marker in DBT_MARKERS):
            return CodeLanguage.DBT
        if any(marker in lowered for marker in SNOWFLAKE_MARKERS):
            return CodeLanguage.SNOWFLAKE
        return CodeLanguage.SQL

    if extension in {".yml", ".yaml"} and "models:" in lowered:
        return CodeLanguage.DBT

    if any(marker in lowered for marker in DBT_MARKERS):
        return CodeLanguage.DBT

    if any(marker in lowered for marker in SNOWFLAKE_MARKERS):
        return CodeLanguage.SNOWFLAKE

    if "select " in lowered or "insert " in lowered or "with " in lowered:
        return CodeLanguage.SQL

    return CodeLanguage.UNKNOWN


def normalize_files(
    code: str | None,
    files: list[ReviewFile] | None,
) -> list[ReviewFile]:
    if files:
        return files
    if code:
        return [ReviewFile(path="submission.py", content=code)]
    return []


def detect_languages(files: list[ReviewFile]) -> dict[str, CodeLanguage]:
    return {file.path: detect_language(file.path, file.content) for file in files}
