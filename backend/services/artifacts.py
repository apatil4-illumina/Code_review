from models.schemas import ReviewFile


def collect_artifacts(
    files: list[ReviewFile],
    pr_title: str | None = None,
    pr_description: str | None = None,
) -> dict:
    return {
        "files": [file.model_dump() for file in files],
        "file_count": len(files),
        "total_lines": sum(file.content.count("\n") + 1 for file in files),
        "pr_title": pr_title or "",
        "pr_description": pr_description or "",
        "diff_summary": _build_diff_summary(files),
    }


def _build_diff_summary(files: list[ReviewFile]) -> str:
    lines: list[str] = []
    for file in files:
        lines.append(f"--- {file.path}")
        for index, line in enumerate(file.content.splitlines(), start=1):
            lines.append(f"+{index:04d}: {line}")
    return "\n".join(lines)
