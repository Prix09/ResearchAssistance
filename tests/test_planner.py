from unittest.mock import patch
from research.planner import create_research_plan
from research.query_decomposer import decompose_query

@patch("research.planner.ChatGroq")
def test_create_research_plan(mock_llm):
    from langchain_core.runnables import RunnableLambda

    mock_llm.return_value = RunnableLambda(
        lambda prompt: '{"plan": ["Identify the topic", "Collect evidence"]}')
    result = create_research_plan(
        query="What is RAG?",
        keywords=["AI", "Retrieval"])

    assert isinstance(result, list)
    assert len(result) == 2

@patch("research.query_decomposer.ChatGroq")
def test_decompose_query(mock_llm):
    from langchain_core.runnables import RunnableLambda
    mock_llm.return_value = RunnableLambda(
        lambda prompt: '{"subquestions": ["What is RAG?", "How does retrieval work?"]}')

    result = decompose_query(
        query="Explain RAG",
        plan=["Understand RAG"],
        max_subquestions=3)
    assert isinstance(result, list)
    assert len(result) <= 3