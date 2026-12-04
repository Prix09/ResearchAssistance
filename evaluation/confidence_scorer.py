
STATUS_SCORES = {
    "Supported": 100,
    "Partially Supported": 60,
    "Contradicted": 0,
    "Unsupported": 0,
    "Unverifiable": 0
}


CONFIDENCE_WEIGHTS = {
    "evidence_support": 0.40,
    "source_quality": 0.25,
    "independent_agreement": 0.20,
    "evidence_completeness": 0.15
}


def calculate_evidence_support(verified_claims):
    if not verified_claims:
        return 0.0

    scores = []

    for claim in verified_claims:
        status = str(
            claim.get("status", "Unverifiable")
        ).strip()

        scores.append(
            STATUS_SCORES.get(status, 0)
        )

    return sum(scores) / len(scores)


def calculate_source_quality(verified_claims, sources):
    if not verified_claims or not sources:
        return 0.0

    source_lookup = {
        str(source.get("source_id")): source
        for source in sources
        if source.get("source_id")
    }

    quality_scores = []

    for claim in verified_claims:
        source_ids = (
            claim.get("supporting_sources", [])
            + claim.get("contradicting_sources", [])
        )

        for source_id in set(source_ids):
            source = source_lookup.get(str(source_id))

            if source is None:
                continue

            try:
                quality_score = float(
                    source.get("quality_score", 0)
                )

                quality_scores.append(
                    max(0.0, min(100.0, quality_score))
                )

            except (TypeError, ValueError):
                continue

    if not quality_scores:
        return 0.0

    return sum(quality_scores) / len(quality_scores)


def get_source_identity(source):
    if source.get("source_type") == "Document":
        return (
            source.get("document_id")
            or source.get("source_id")
            or source.get("source")
        )

    return (
        source.get("url")
        or source.get("source_id")
    )


def calculate_independent_agreement(
    verified_claims,
    sources
):
    if not verified_claims:
        return 0.0

    source_lookup = {
        str(source.get("source_id")): source
        for source in sources
        if source.get("source_id")
    }

    agreement_scores = []

    for claim in verified_claims:
        supporting_ids = set(
            claim.get("supporting_sources", [])
        )

        contradicting_ids = set(
            claim.get("contradicting_sources", [])
        )

        supporting_identities = set()
        contradicting_identities = set()

        for source_id in supporting_ids:
            source = source_lookup.get(str(source_id))

            if source:
                identity = get_source_identity(source)

                if identity:
                    supporting_identities.add(identity)

        for source_id in contradicting_ids:
            source = source_lookup.get(str(source_id))

            if source:
                identity = get_source_identity(source)

                if identity:
                    contradicting_identities.add(identity)

        if supporting_identities and contradicting_identities:
            score = 50.0

        elif len(supporting_identities) > 1:
            score = 100.0

        elif len(supporting_identities) == 1:
            score = 50.0

        else:
            score = 0.0

        agreement_scores.append(score)

    return sum(agreement_scores) / len(agreement_scores)


def calculate_evidence_completeness(verified_claims):
    if not verified_claims:
        return 0.0

    completeness_scores = []

    for claim in verified_claims:
        status = str(
            claim.get("status", "Unverifiable")
        ).strip()

        supporting_sources = claim.get(
            "supporting_sources",
            []
        )

        contradicting_sources = claim.get(
            "contradicting_sources",
            []
        )

        if status == "Supported" and supporting_sources:
            score = 100.0

        elif status == "Partially Supported" and (
            supporting_sources or contradicting_sources
        ):
            score = 60.0

        elif status == "Contradicted" and contradicting_sources:
            score = 100.0

        elif status == "Unsupported":
            score = 40.0

        else:
            score = 0.0

        completeness_scores.append(score)

    return sum(completeness_scores) / len(completeness_scores)


def calculate_confidence(verified_claims, sources):
    evidence_support = calculate_evidence_support(
        verified_claims
    )

    source_quality = calculate_source_quality(
        verified_claims,
        sources
    )

    independent_agreement = calculate_independent_agreement(
        verified_claims,
        sources
    )

    evidence_completeness = calculate_evidence_completeness(
        verified_claims
    )

    factors = {
        "evidence_support": evidence_support,
        "source_quality": source_quality,
        "independent_agreement": independent_agreement,
        "evidence_completeness": evidence_completeness
    }

    confidence_score = sum(
        factors[factor] * weight
        for factor, weight in CONFIDENCE_WEIGHTS.items()
    )

    confidence_score = round(
        max(0.0, min(100.0, confidence_score)),
        2
    )

    if confidence_score >= 80:
        confidence_label = "High"

    elif confidence_score >= 60:
        confidence_label = "Moderate"

    elif confidence_score >= 40:
        confidence_label = "Low"

    else:
        confidence_label = "Very Low"

    return {
        "confidence_score": confidence_score,
        "confidence_label": confidence_label,
        "factors": {
            key: round(value, 2)
            for key, value in factors.items()
        }
    }
