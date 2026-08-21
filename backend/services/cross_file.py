from collections import defaultdict

from models.schemas import CodeLanguage, ReviewFile, StaticFinding


def run_cross_file_review(
    files: list[ReviewFile],
    languages: dict[str, CodeLanguage],
) -> list[StaticFinding]:
    findings: list[StaticFinding] = []
    table_to_files: dict[str, list[str]] = defaultdict(list)

    for file in files:
        language = languages.get(file.path, CodeLanguage.UNKNOWN)
        if language not in {CodeLanguage.SQL, CodeLanguage.DBT, CodeLanguage.SNOWFLAKE, CodeLanguage.PYTHON}:
            continue

        for token in _extract_table_like_tokens(file.content):
            table_to_files[token.lower()].append(file.path)

    for table, owners in table_to_files.items():
        if len(owners) > 1:
            findings.append(
                StaticFinding(
                    file=owners[0],
                    severity="warning",
                    message=(
                        f"Multiple files touch '{table}' ({', '.join(owners)}). "
                        "Verify shared assumptions across languages."
                    ),
                    category="cross_file",
                )
            )

    return findings


def _extract_table_like_tokens(content: str) -> set[str]:
    tokens: set[str] = set()
    for line in content.splitlines():
        lowered = line.lower()
        for keyword in ("from ", "join ", "into ", "update ", "table ", "ref(", "source("):
            if keyword in lowered:
                parts = line.replace("(", " ").replace(")", " ").replace(",", " ").split()
                for part in parts:
                    cleaned = part.strip("'\".`")
                    if cleaned and cleaned[0].isalpha() and "." in cleaned or "_" in cleaned:
                        tokens.add(cleaned)
    return tokens
