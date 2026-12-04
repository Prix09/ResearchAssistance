from unittest.mock import patch
from research.tavily_search import search_web
from research.content_extractor import extract_content

@patch("research.tavily_search.TavilySearch")
def test_search_web(mock_tavily):
    mock_tavily.return_value.invoke.return_value = {
        "results": [
            {
                "title": "Test Source",
                "url": "https://example.com",
                "content": "Research information",
                "raw_content": "Detailed research information"
            }
        ]
    }
    result = search_web("ResearchAssistance")
    assert "results" in result
    assert len(result["results"]) == 1

def test_extract_content():
    results = {
        "results": [
            {
                "title": "Test Source",
                "url": "https://example.com",
                "raw_content": "Research information"
            }
        ]
    }
    result = extract_content(results)
    assert len(result) == 1
    assert result[0]["title"] == "Test Source"
    assert result[0]["content"] == "Research information"

def test_extract_content_empty_results():
    assert extract_content({"results": []}) == []