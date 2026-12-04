
from functools import lru_cache

from langgraph.graph import StateGraph, START, END

from graph.state import ResearchState
from graph.checkpointer import get_checkpointer

from graph.nodes import (
    initialize_research,
    create_plan,
    approve_research_plan,
    decompose_research_query,
    retrieve_evidence,
    rank_evidence,
    generate_findings,
    verify_findings,
    check_contradictions,
    create_final_report,
    handle_research_error
)


def route_after_approval(state):
    if state.get("plan_approved") is True:
        return "continue"

    return "end"


def route_after_retrieval(state):
    if state.get("sources"):
        return "continue"

    return "error"


def route_after_ranking(state):
    if state.get("ranked_sources"):
        return "continue"

    return "error"


def route_after_findings(state):
    if state.get("claims"):
        return "continue"

    return "error"


def route_after_verification(state):
    if state.get("verified_claims"):
        return "continue"

    return "error"


def route_after_report(state):
    if state.get("status") == "completed":
        return "end"

    return "error"


@lru_cache(maxsize=1)
def build_workflow():
    workflow = StateGraph(ResearchState)

    workflow.add_node("initialize_research", initialize_research)
    workflow.add_node("create_plan", create_plan)
    workflow.add_node("approve_research_plan", approve_research_plan)
    workflow.add_node("decompose_research_query", decompose_research_query)
    workflow.add_node("retrieve_evidence", retrieve_evidence)
    workflow.add_node("rank_evidence", rank_evidence)
    workflow.add_node("generate_findings", generate_findings)
    workflow.add_node("verify_findings", verify_findings)
    workflow.add_node("check_contradictions", check_contradictions)
    workflow.add_node("create_final_report", create_final_report)
    workflow.add_node("handle_research_error", handle_research_error)

    workflow.add_edge(START, "initialize_research")
    workflow.add_edge("initialize_research", "create_plan")
    workflow.add_edge("create_plan", "approve_research_plan")

    workflow.add_conditional_edges(
        "approve_research_plan",
        route_after_approval,
        {
            "continue": "decompose_research_query",
            "end": END
        }
    )

    workflow.add_edge(
        "decompose_research_query",
        "retrieve_evidence"
    )

    workflow.add_conditional_edges(
        "retrieve_evidence",
        route_after_retrieval,
        {
            "continue": "rank_evidence",
            "error": "handle_research_error"
        }
    )

    workflow.add_conditional_edges(
        "rank_evidence",
        route_after_ranking,
        {
            "continue": "generate_findings",
            "error": "handle_research_error"
        }
    )

    workflow.add_conditional_edges(
        "generate_findings",
        route_after_findings,
        {
            "continue": "verify_findings",
            "error": "handle_research_error"
        }
    )

    workflow.add_conditional_edges(
        "verify_findings",
        route_after_verification,
        {
            "continue": "check_contradictions",
            "error": "handle_research_error"
        }
    )

    workflow.add_edge(
        "check_contradictions",
        "create_final_report"
    )

    workflow.add_conditional_edges(
        "create_final_report",
        route_after_report,
        {
            "end": END,
            "error": "handle_research_error"
        }
    )

    workflow.add_edge("handle_research_error", END)

    return workflow.compile(
        checkpointer=get_checkpointer()
    )
