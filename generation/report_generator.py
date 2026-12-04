
import json
import logging
import re

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.output_parsers import PydanticOutputParser

from config import (
    GROQ_API_KEY,
    MODEL_NAME,
    LLM_TIMEOUT,
    MAX_LLM_OUTPUT_TOKENS
)

from utils.token_manager import manage_context
from utils.prompt_templates import REPORT_GENERATION_PROMPT


logger = logging.getLogger(__name__)


class ResearchReport(BaseModel):
    title: str = Field(description="Title of the research report")
    executive_summary: str = Field(description="Brief overview of findings")
    findings: list[str] = Field(description="Main research findings")
    perspectives: list[str] = Field(
        description="Different perspectives found in the evidence"
    )
    limitations: list[str] = Field(
        description="Limitations and gaps in the available evidence"
    )


REQUIRED_FIELDS = [
    "title",
    "executive_summary",
    "findings",
    "perspectives",
    "limitations"
]


def extract_json(response):
    content = (
        response.content
        if hasattr(response, "content")
        else str(response)
    )

    if isinstance(content, list):
        content = "\n".join(
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )

    content = str(content).strip()
    content = re.sub(
        r"^```(?:json)?\s*",
        "",
        content,
        flags=re.IGNORECASE
    )
    content = re.sub(r"\s*```$", "", content)

    start = content.find("{")
    end = content.rfind("}")

    if start < 0 or end <= start:
        raise ValueError(
            "The model did not return a complete JSON object."
        )

    return content[start:end + 1]


def parse_report(response):
    data = json.loads(extract_json(response))
    result = ResearchReport.model_validate(data)

    for field in REQUIRED_FIELDS:
        value = getattr(result, field)

        if isinstance(value, str) and not value.strip():
            raise ValueError(
                f"The generated report has an empty {field} field."
            )

        if isinstance(value, list) and not value:
            raise ValueError(
                f"The generated report has an empty {field} list."
            )

    return result


def normalize_claims(claims):
    normalized = []

    for item in claims or []:
        if isinstance(item, dict):
            claim_text = str(
                item.get("claim", "")
            ).strip()

            if not claim_text:
                continue

            normalized.append({
                "claim": claim_text,
                "status": str(
                    item.get("status", "Unspecified")
                ),
                "supporting_sources": item.get(
                    "supporting_sources",
                    []
                ),
                "contradicting_sources": item.get(
                    "contradicting_sources",
                    []
                ),
                "explanation": str(
                    item.get("explanation", "")
                ),
                "confidence_score": item.get(
                    "confidence_score"
                ),
                "confidence_label": item.get(
                    "confidence_label",
                    "Not available"
                ),
                "confidence_factors": item.get(
                    "confidence_factors",
                    {}
                )
            })

        elif isinstance(item, str) and item.strip():
            normalized.append({
                "claim": item.strip(),
                "status": "Unspecified",
                "supporting_sources": [],
                "contradicting_sources": [],
                "explanation": "",
                "confidence_score": None,
                "confidence_label": "Not available",
                "confidence_factors": {}
            })

    return normalized


def balance_sources(sources):
    documents = []
    web_sources = []
    other_sources = []

    for source in sources or []:
        source_type = str(
            source.get("source_type", "")
        ).lower()

        if source_type == "document":
            documents.append(source)

        elif source_type == "web":
            web_sources.append(source)

        else:
            other_sources.append(source)

    balanced = []
    max_length = max(
        len(documents),
        len(web_sources),
        len(other_sources)
    )

    for index in range(max_length):
        if index < len(documents):
            balanced.append(documents[index])

        if index < len(web_sources):
            balanced.append(web_sources[index])

        if index < len(other_sources):
            balanced.append(other_sources[index])

    return balanced


def prepare_evidence(sources, max_tokens=1000):
    ordered_sources = balance_sources(sources)

    selected_sources = manage_context(
        ordered_sources,
        max_tokens=max_tokens
    )

    evidence = []

    for source in selected_sources:
        content = source.get(
            "content",
            source.get("page_content", "")
        )

        if not content:
            continue

        evidence.append({
            "source_id": source.get("source_id", "Unknown"),
            "source_type": source.get("source_type", "Unknown"),
            "title": source.get("title", "Untitled Source"),
            "url": source.get("url", ""),
            "content": content
        })

    return evidence


def create_fallback_report(query, claims, reason=""):
    supported_claims = [
        item for item in claims
        if item["status"].lower() in {
            "supported",
            "partially supported"
        }
    ]

    findings = [
        (
            f"{item['claim']} "
            f"(Verification status: {item['status']})"
        )
        for item in supported_claims
    ]

    if not findings:
        findings = [
            "No claims were classified as Supported or Partially Supported. "
            "Review the verification results before drawing conclusions."
        ]

    summary_claims = [
        item["claim"]
        for item in supported_claims[:3]
    ]

    summary = (
        "This report was assembled from the available claim-verification "
        "results because structured narrative generation did not complete. "
    )

    if summary_claims:
        summary += " ".join(summary_claims)
    else:
        summary += (
            "The available evidence did not establish supported findings."
        )

    limitations = [
        "The report uses verified claims rather than a complete LLM-generated "
        "research narrative.",
        "The report's depth is limited by the supplied evidence and "
        "verification results."
    ]

    if reason:
        limitations.append(
            f"Report-generation issue: {reason[:300]}"
        )

    report = ResearchReport(
        title=f"Research Report: {query.strip()[:150]}",
        executive_summary=summary,
        findings=findings,
        perspectives=[
            "No additional perspectives were generated. Consult the source "
            "evidence and verification results for differing viewpoints."
        ],
        limitations=limitations
    ).model_dump()

    report["_generation_status"] = "fallback"
    report["_generation_message"] = (
        "This report was assembled from verified claims because the "
        "LLM did not return a complete structured report."
    )

    return report


def generate_report(query, claims, sources):
    if not query or not str(query).strip():
        raise ValueError("A research question is required.")

    if not claims:
        raise ValueError(
            "No verified claims are available for report generation."
        )

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Configure it in your .env file."
        )

    normalized_claims = normalize_claims(claims)

    if not normalized_claims:
        raise ValueError(
            "No usable claims are available for report generation."
        )

    parser = PydanticOutputParser(
        pydantic_object=ResearchReport
    )

    evidence = prepare_evidence(
        sources,
        max_tokens=1000
    )

    prompt = REPORT_GENERATION_PROMPT.partial(
        format_instructions=parser.get_format_instructions()
    )

    messages = prompt.format_messages(
        query=str(query).strip(),
        claims=json.dumps(
            normalized_claims,
            ensure_ascii=False
        ),
        evidence=json.dumps(
            evidence,
            ensure_ascii=False
        )
    )

    llm = ChatGroq(
        model=MODEL_NAME,
        api_key=GROQ_API_KEY,
        temperature=0,
        timeout=LLM_TIMEOUT,
        max_tokens=max(
            1200,
            int(MAX_LLM_OUTPUT_TOKENS)
        )
    )

    try:
        response = llm.invoke(messages)
        result = parse_report(response)
        output = result.model_dump()

        output["_generation_status"] = "llm"
        output["_generation_message"] = (
            "The report was generated and validated by the configured LLM."
        )

        logger.info("Report generation succeeded.")

        return output

    except Exception as error:
        logger.exception(
            "Structured report generation failed."
        )

        return create_fallback_report(
            str(query),
            normalized_claims,
            reason=str(error)
        )
