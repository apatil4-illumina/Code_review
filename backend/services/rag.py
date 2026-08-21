"""RAG layer — Chroma DB for org standards retrieval (hackathon pattern)."""

from pathlib import Path

import yaml
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings

from config import get_settings

_chroma_store: Chroma | None = None


def _flatten_standards(standards: dict, prefix: str = "") -> list[dict]:
    """Convert nested YAML standards into flat documents for indexing."""
    docs: list[dict] = []
    for key, value in standards.items():
        full_key = f"{prefix}.{key}" if prefix else key
        if isinstance(value, list):
            for item in value:
                docs.append({"content": str(item), "metadata": {"category": full_key}})
        elif isinstance(value, dict):
            docs.extend(_flatten_standards(value, full_key))
        else:
            docs.append({"content": f"{full_key}: {value}", "metadata": {"category": full_key}})
    return docs


def _get_embeddings():
    settings = get_settings()
    provider = settings.llm_provider.lower()

    if provider == "bedrock":
        from langchain_aws import BedrockEmbeddings

        kwargs = {
            "model_id": settings.bedrock_embedding_model_id,
            "region_name": settings.aws_region,
        }
        if settings.aws_profile:
            kwargs["credentials_profile_name"] = settings.aws_profile
        elif settings.aws_access_key_id and settings.aws_secret_access_key:
            kwargs["aws_access_key_id"] = settings.aws_access_key_id
            kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
        return BedrockEmbeddings(**kwargs)

    if provider == "azure_openai":
        from langchain_openai import AzureOpenAIEmbeddings

        return AzureOpenAIEmbeddings(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            azure_deployment=settings.azure_openai_deployment_name,
        )

    return OpenAIEmbeddings(api_key=settings.openai_api_key or "not-set")


def get_chroma_store() -> Chroma | None:
    global _chroma_store
    settings = get_settings()
    if not settings.rag_enabled:
        return None

    if _chroma_store is not None:
        return _chroma_store

    standards_path = Path(settings.org_standards_path)
    if not standards_path.exists():
        return None

    with standards_path.open("r", encoding="utf-8") as handle:
        standards = yaml.safe_load(handle) or {}

    docs = _flatten_standards(standards)
    if not docs:
        return None

    texts = [doc["content"] for doc in docs]
    metadatas = [doc["metadata"] for doc in docs]

    _chroma_store = Chroma.from_texts(
        texts=texts,
        metadatas=metadatas,
        embedding=_get_embeddings(),
        persist_directory=settings.chroma_persist_dir,
    )
    return _chroma_store


def retrieve_relevant_standards(query: str, languages: list[str] | None = None) -> str:
    """Retrieve the most relevant org standards for the given code context."""
    settings = get_settings()
    if not settings.rag_enabled:
        return ""

    store = get_chroma_store()
    if store is None:
        return ""

    search_query = query
    if languages:
        search_query = f"{', '.join(languages)} code review: {query}"

    results = store.similarity_search(search_query, k=settings.rag_top_k)
    if not results:
        return ""

    lines = ["Relevant organization standards (RAG-retrieved):"]
    for doc in results:
        category = doc.metadata.get("category", "general")
        lines.append(f"- [{category}] {doc.page_content}")
    return "\n".join(lines)
