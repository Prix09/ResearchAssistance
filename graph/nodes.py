
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

from langgraph.types import interrupt

from config import (
    MAX_SUBQUESTIONS,
    MAX_CONCURRENT_EXTRACTIONS
)

from research.planner import create_research_plan
from research.query_decomposer import decompose_query
from research.evidence_collector import collect_evidence
from research.research_synthesizer import synthesize_research

from evaluation.source_ranker import rank_sources
from evaluation.claim_extractor import extract_claims
from evaluation.claim_verifier import verify_claim
from evaluation.confidence_scorer import calculate_confidence
from evaluation.contradiction_detector import detect_contradictions

from generation.report_generator import (
    generate_report,
    normalize_claims
)

from generation.bibliography import generate_bibliography


def initialize_research(state):
    return {
        "research_id": state.get("research_id") or str(uuid4()),
        "errors": [],
        "status": "started"
    }


def create_plan(state):
    plan = create_research_plan(
        query=state["query"],
        keywords=state.get("keywords", [])
    )

    return {
        "research_plan": plan,
        "status": "plan_created"
    }


def approve_research_plan(state):
    decision = interrupt({
        "type": "research_plan_approval",
        "plan": state.get("research_plan", [])
    })

    approved = (
        decision is True
        or (
            isinstance(decision, dict)
            and decision.get("approved") is True
        )
    )

    return {
        "plan_approved": approved,
        "status": "approved" if approved else "rejected"
    }


def decompose_research_query(state):
    subquestions = decompose_query(
        query=state["query"],
        plan=state.get("research_plan", []),
        max_subquestions=MAX_SUBQUESTIONS
    )

    if not subquestions:
        raise ValueError(
            "The research question could not be decomposed."
        )

    return {
        "subquestions": subquestions[:MAX_SUBQUESTIONS]
    }


def retrieve_evidence(state):
    sources = collect_evidence(
        subquestions=state["subquestions"],
        research_mode=state["research_mode"],
        research_id=state.get("research_id"),
        document_ids=state.get("document_ids", []),
        uploaded_files=state.get("uploaded_files", [])
    )

    if not sources:
        return {
            "sources": [],
            "errors": [
                "No research evidence could be collected."
            ]
        }

    return {
        "sources": sources
    }


def rank_evidence(state):
    ranked_sources = rank_sources(
        state.get("sources", []),
        query=state.get("query", "")
    )

    if not ranked_sources:
        return {
            "ranked_sources": [],
            "errors": [
                "No sources were available for ranking."
            ]
        }

    return {
        "ranked_sources": ranked_sources
    }


def generate_findings(state):
    findings = synthesize_research(
        query=state["query"],
        sources=state.get("ranked_sources", [])
    )

    if not findings or not str(findings).strip():
        return {
            "findings": "",
            "claims": [],
            "errors": [
                "Research synthesis did not produce findings."
            ]
        }

    claims = extract_claims(findings)

    if not claims:
        return {
            "findings": findings,
            "claims": [],
            "errors": [
                "No complete, verifiable claims could be extracted."
            ]
        }

    return {
        "findings": findings,
        "claims": claims
    }


def verify_single_claim(claim, sources):
    try:
        result = verify_claim(
            claim=claim,
            sources=sources
        )

        result["claim"] = claim

        return result

    except Exception as error:
        return {
            "claim": claim,
            "status": "Unverifiable",
            "explanation": (
                "Claim verification could not be completed: "
                f"{str(error)[:300]}"
            ),
            "supporting_sources": [],
            "contradicting_sources": []
        }


def verify_findings(state):
    claims = state.get("claims", [])
    ranked_sources = state.get("ranked_sources", [])

    if not claims:
        return {
            "verified_claims": [],
            "errors": [
                "No claims were available for verification."
            ]
        }

    workers = max(
        1,
        min(
            int(MAX_CONCURRENT_EXTRACTIONS),
            len(claims)
        )
    )

    with ThreadPoolExecutor(max_workers=workers) as executor:
        verified_claims = list(
            executor.map(
                lambda claim: verify_single_claim(
                    claim,
                    ranked_sources
                ),
                claims
            )
        )

    for result in verified_claims:
        claim_confidence = calculate_confidence(
            verified_claims=[result],
            sources=ranked_sources
        )

        result["confidence_score"] = (
            claim_confidence["confidence_score"]
        )

        result["confidence_label"] = (
            claim_confidence["confidence_label"]
        )

        result["confidence_factors"] = (
            claim_confidence["factors"]
        )

    if len(verified_claims) != len(claims):
        raise ValueError(
            "Not all extracted claims received verification results."
        )

    overall_confidence = calculate_confidence(
        verified_claims=verified_claims,
        sources=ranked_sources
    )

    return {
        "verified_claims": verified_claims,
        "confidence": {
            "overall_score": overall_confidence[
                "confidence_score"
            ],
            "overall_label": overall_confidence[
                "confidence_label"
            ],
            "factors": overall_confidence["factors"]
        }
    }


def check_contradictions(state):
    claims = [
        item.get("claim", "")
        for item in state.get("verified_claims", [])
        if item.get("claim")
    ]

    contradictions = detect_contradictions(claims)

    return {
        "contradictions": contradictions
    }


def create_final_report(state):
    verified_claims = state.get("verified_claims", [])
    ranked_sources = state.get("ranked_sources", [])

    if not verified_claims:
        return {
            "status": "failed",
            "errors": [
                "A final report could not be generated because no verified claims were available."
            ]
        }

    report = generate_report(
        query=state["query"],
        claims=verified_claims,
        sources=ranked_sources
    )

    bibliography = generate_bibliography(
        ranked_sources
    )

    return {
        "report": report,
        "verified_claims": normalize_claims(verified_claims),
        "bibliography": bibliography,
        "status": "completed"
    }


def handle_research_error(state):
    errors = state.get("errors", [])

    if not errors:
        errors = [
            "Research could not continue because no usable evidence or findings were produced."
        ]

    return {
        "status": "failed",
        "errors": errors
    }
