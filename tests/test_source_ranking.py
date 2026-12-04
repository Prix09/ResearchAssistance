from evaluation.source_ranker import (
    calculate_source_score,
    get_source_quality,
    rank_sources)

def test_calculate_source_score():
    source = {
        "relevance": 90,
        "credibility": 80,
        "primary_source": 70,
        "recency": 60,
        "completeness": 50
    }
    assert calculate_source_score(source) == 75.0

def test_source_quality():
    assert get_source_quality(90) == "High"
    assert get_source_quality(70) == "Good"
    assert get_source_quality(50) == "Low"
    assert get_source_quality(20) == "Very Low"

def test_rank_sources():
    sources = [
        {
            "source_id": "S1",
            "relevance": 90,
            "credibility": 90,
            "primary_source": 90,
            "recency": 90,
            "completeness": 90
        },
        {
            "source_id": "S2",
            "relevance": 30,
            "credibility": 30,
            "primary_source": 30,
            "recency": 30,
            "completeness": 30
        }
    ]
    result = rank_sources(sources)
    assert len(result) == 1
    assert result[0]["source_id"] == "S1"
    assert result[0]["quality_score"] == 90