from langgraph.graph import END

def route_after_approval(state):
    if state.get("plan_approved"):
        return "decompose_query"
    return END

def route_after_retrieval(state):
    if state.get("sources"):
        return "rank_sources"
    return "handle_error"

def route_after_ranking(state):
    if state.get("ranked_sources"):
        return "synthesize"
    return "handle_error"

def route_after_synthesis(state):
    if state.get("claims"):
        return "verify_claims"
    return "handle_error"

def route_after_verification(state):
    if state.get("verified_claims"):
        return "detect_contradictions"
    return "handle_error"