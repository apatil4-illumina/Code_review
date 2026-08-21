from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from graph.workflow import build_review_graph
from models.schemas import LineageGraph, ReviewRequest, ReviewResponse
from services.detector import normalize_files

app = FastAPI(
    title="Code Review Agent",
    description="Multi-language code review agent powered by LangGraph",
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

review_graph = build_review_graph()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/review", response_model=ReviewResponse)
def review_code(request: ReviewRequest):
    files = normalize_files(request.code, request.files)
    if not files:
        raise HTTPException(status_code=400, detail="Provide either `code` or `files`.")

    result = review_graph.invoke(
        {
            "files": files,
            "pr_title": request.pr_title or "",
            "pr_description": request.pr_description or "",
        }
    )

    return ReviewResponse(
        detected_languages=result.get("detected_languages", []),
        static_findings=result.get("static_findings", []),
        lineage=result.get("lineage") or LineageGraph(),
        findings=result.get("findings", []),
        report=result.get("report", ""),
        skipped_org_standards=result.get("skipped_org_standards", False),
        validation=result.get("validation"),
        metadata={
            "file_count": len(files),
            "llm_calls": 2,
            "pipeline": "deterministic_checks -> rag -> review_llm -> validate_llm",
            "prompt_preview": (result.get("prompt") or "")[:500],
        },
    )
