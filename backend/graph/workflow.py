from langgraph.graph import END, START, StateGraph

from graph.state import ReviewState
from graph.nodes import (
    build_prompt_node,
    call_llm_node,
    collect_artifacts_node,
    cross_file_review_node,
    detect_code_type_node,
    load_org_standards_node,
    run_static_checks_node,
    build_lineage_node,
    should_skip_org_standards,
    validate_llm_node,
)


def build_review_graph():
    graph = StateGraph(ReviewState)

    # ── Deterministic pre-checks (no LLM cost) ──────────────────────────────
    graph.add_node("detect_code_type", detect_code_type_node)
    graph.add_node("collect_artifacts", collect_artifacts_node)
    graph.add_node("run_static_checks", run_static_checks_node)
    graph.add_node("cross_file_review", cross_file_review_node)
    graph.add_node("build_lineage", build_lineage_node)

    # ── Context building (RAG + org standards) ─────────────────────────────
    graph.add_node("load_org_standards", load_org_standards_node)
    graph.add_node("build_prompt", build_prompt_node)

    # ── Hybrid AI pipeline (2 LLM calls — hackathon pattern) ────────────────
    graph.add_node("call_llm", call_llm_node)          # Role 1: generate
    graph.add_node("validate_llm", validate_llm_node)  # Role 2: adversarial validate

    graph.add_edge(START, "detect_code_type")
    graph.add_edge("detect_code_type", "collect_artifacts")
    graph.add_edge("collect_artifacts", "run_static_checks")
    graph.add_edge("run_static_checks", "cross_file_review")
    graph.add_edge("cross_file_review", "build_lineage")
    graph.add_conditional_edges(
        "build_lineage",
        should_skip_org_standards,
        {
            "skip": "build_prompt",
            "load": "load_org_standards",
        },
    )
    graph.add_edge("load_org_standards", "build_prompt")
    graph.add_edge("build_prompt", "call_llm")
    graph.add_edge("call_llm", "validate_llm")
    graph.add_edge("validate_llm", END)

    return graph.compile()
