from pathlib import Path

import yaml

from config import get_settings


def load_org_standards() -> dict:
    settings = get_settings()
    path = Path(settings.org_standards_path)
    if not path.exists():
        return {}

    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def format_org_standards(standards: dict) -> str:
    if not standards:
        return "No organization standards configured."

    sections: list[str] = ["Organization Standards:"]
    for key, value in standards.items():
        sections.append(f"\n[{key}]")
        if isinstance(value, list):
            sections.extend(f"- {item}" for item in value)
        elif isinstance(value, dict):
            for sub_key, sub_value in value.items():
                sections.append(f"- {sub_key}: {sub_value}")
        else:
            sections.append(f"- {value}")
    return "\n".join(sections)
