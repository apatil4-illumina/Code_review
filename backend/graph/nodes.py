from services.artifacts import collect_artifacts
from services.cross_file import run_cross_file_review
from services.detector import detect_languages
from services.lineage import build_lineage_graph
from services.llm import build_prompt, run_llm_review, run_llm_validation
from services.org_standards import format_org_standards, load_org_standards
from services.rag import retrieve_relevant_standards
from services.static_checks import has_hard_errors, run_static_checks


def detect_code_type_node(state):
    languages = detect_languages(state["files"])
    unique = sorted(set(languages.values()), key=lambda item: item.value)
    return {
        "languages": languages,
        "detected_languages": unique,
    }


def collect_artifacts_node(state):
    artifacts = collect_artifacts(
        files=state["files"],
        pr_title=state.get("pr_title"),
        pr_description=state.get("pr_description"),
    )
    return {"artifacts": artifacts}


def run_static_checks_node(state):
    findings = run_static_checks(state["files"], state["languages"])
    return {"static_findings": findings}


def cross_file_review_node(state):
    findings = run_cross_file_review(state["files"], state["languages"])
    merged = state.get("static_findings", []) + findings
    return {"static_findings": merged}


def build_lineage_node(state):
    lineage = build_lineage_graph(state["files"], state["languages"])
    return {"lineage": lineage}


def should_skip_org_standards(state):
    if has_hard_errors(state.get("static_findings", [])):
        return "skip"
    return "load"


def load_org_standards_node(state):
    standards = load_org_standards()
    standards_text = format_org_standards(standards)

    # RAG: retrieve only the standards relevant to this specific code
    code_snippet = state["artifacts"]["diff_summary"][:2000]
    languages = [lang.value for lang in state.get("detected_languages", [])]
    rag_context = retrieve_relevant_standards(code_snippet, languages)

    return {
        "org_standards": standards,
        "org_standards_text": standards_text,
        "rag_context": rag_context,
        "skipped_org_standards": False,
    }


def build_prompt_node(state):
    skipped = has_hard_errors(state.get("static_findings", []))
    org_text = (
        "Skipped because hard errors were found."
        if skipped
        else state.get("org_standards_text") or format_org_standards(load_org_standards())
    )
    rag_context = "" if skipped else state.get("rag_context", "")

    prompt = build_prompt(
        diff_summary=state["artifacts"]["diff_summary"],
        static_findings=state.get("static_findings", []),
        lineage=state["lineage"],
        org_standards_text=org_text,
        skipped_org_standards=skipped,
        languages=[lang.value for lang in state.get("detected_languages", [])],
        rag_context=rag_context,
    )
    return {
        "prompt": prompt,
        "skipped_org_standards": skipped,
    }


def call_llm_node(state):
    """Role 1: Generate initial findings."""
    findings, report = run_llm_review(state["prompt"])
    return {
        "draft_findings": findings,
        "draft_report": report,
    }


def validate_llm_node(state):
    """Role 2: Adversarial self-correction — validate and refine."""
    findings, report, validation = run_llm_validation(
        original_prompt=state["prompt"],
        draft_findings=state.get("draft_findings", []),
        draft_report=state.get("draft_report", ""),
    )
    return {
        "findings": findings,
        "report": report,
        "validation": validation,
    }
