from graph.workflow import build_workflow
from graph.nodes import initialize_research

def test_initialize_research():
    result = initialize_research({
        "query": "What is RAG?"
    })
    assert result["research_id"]
    assert result["status"] == "started"
    assert result["errors"] == []

def test_workflow_compilation():
    workflow = build_workflow()
    assert workflow is not None