
from typing import TypedDict, Any


class ResearchState(TypedDict, total=False):
    user_id: str
    research_id: str
    thread_id: str
    query: str
    research_mode: str
    keywords: list[str]
    uploaded_files: list[Any]
    document_ids: list[str]
    research_plan: list[str]
    plan_approved: bool
    subquestions: list[str]
    sources: list[dict]
    ranked_sources: list[dict]
    findings: str
    claims: list[str]
    verified_claims: list[dict]
    contradictions: dict
    confidence: dict
    report: dict
    bibliography: list[dict]
    errors: list[str]
    status: str
