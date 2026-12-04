from evaluation.claim_extractor import extract_claims
from evaluation.claim_verifier import verify_claim
from evaluation.confidence_scorer import calculate_confidence
from evaluation.contradiction_detector import detect_contradictions

def test_extract_claims_with_empty_text():
    assert extract_claims("") == []

def test_verify_claim_without_sources():
    result = verify_claim(
        claim="Python is a programming language.",sources=[])
    assert result["status"] == "Unverifiable"

def test_confidence_score():
    result = calculate_confidence(
        verification_status="Supported",
        source_quality=90,
        independent_agreement=80,
        evidence_completeness=90)
    assert result["confidence_score"] == 92.0
    assert result["confidence_label"] == "High"

def test_unsupported_claim_confidence():
    result = calculate_confidence(
        verification_status="Unsupported",
        source_quality=80,
        independent_agreement=70,
        evidence_completeness=80)
    assert result["confidence_score"] == 0
    assert result["confidence_label"] == "Very Low"

def test_contradiction_detection_with_one_claim():
    result = detect_contradictions(["Python is a programming language."])
    assert result["has_contradiction"] is False