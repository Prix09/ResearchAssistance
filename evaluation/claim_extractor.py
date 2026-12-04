
import re

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from config import (
    GROQ_API_KEY,
    MODEL_NAME,
    LLM_TIMEOUT,
    MAX_CLAIMS,
    MAX_CLAIM_INPUT_TOKENS,
    MAX_LLM_OUTPUT_TOKENS
)

from utils.token_manager import truncate_text


class Claim(BaseModel):
    claim: str = Field(
        description=(
            "One complete, atomic and independently verifiable "
            "factual statement"
        )
    )


class ClaimList(BaseModel):
    claims: list[Claim]


def normalize_claim(claim):
    return re.sub(
        r"\s+",
        " ",
        str(claim).strip().lower()
    ).rstrip(" .!?")


def is_complete_claim(claim):
    words = str(claim).strip().split()

    if len(words) < 4:
        return False

    if str(claim).strip().endswith(
        (",", ":", ";", "-", "—")
    ):
        return False

    return True


def extract_claims(text):
    if not text or not str(text).strip():
        return []

    if not GROQ_API_KEY:
        raise ValueError(
            "GROQ_API_KEY is missing. Configure it in your .env file."
        )

    parser = PydanticOutputParser(
        pydantic_object=ClaimList
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a precise factual claim extraction assistant. "
            "Extract important factual statements from the supplied "
            "research synthesis for independent evidence verification.\n\n"

            "CLAIM RULES:\n"
            "1. Each claim must express one independently verifiable fact.\n"
            "2. Split compound statements into separate claims.\n"
            "3. Keep each claim complete and understandable on its own.\n"
            "4. Preserve names, numbers, dates, conditions, qualifiers "
            "and technical terms exactly as stated.\n"
            "5. Do not turn recommendations into established facts.\n"
            "6. Do not turn possibilities into certainties.\n"
            "7. Do not add information that is absent from the synthesis.\n"
            "8. Do not combine information from different sources into "
            "a claim unless the synthesis explicitly makes that combined "
            "statement.\n"
            "9. Preserve distinctions between uploaded-document findings "
            "and additional web findings.\n"
            "10. Extract relevant claims from both document findings and "
            "web findings when both contain useful factual information.\n"
            "11. Do not create artificial claims just to include a source.\n"
            "12. Avoid duplicates and preserve materially different claims.\n"
            "13. Return claims in the order they appear in the synthesis.\n"
            "14. Return no more than {max_claims} claims.\n\n"
            "Prefer a smaller number of accurate atomic claims over "
            "broad or compound claims.\n\n"
            "{format_instructions}"
        ),
        (
            "human",
            "Research synthesis:\n{text}"
        )
    ])

    llm = ChatGroq(
        model=MODEL_NAME,
        api_key=GROQ_API_KEY,
        temperature=0,
        timeout=LLM_TIMEOUT,
        max_tokens=MAX_LLM_OUTPUT_TOKENS
    )

    chain = prompt | llm | parser

    limited_text = truncate_text(
        str(text),
        MAX_CLAIM_INPUT_TOKENS
    )

    result = chain.invoke({
        "text": limited_text,
        "max_claims": MAX_CLAIMS,
        "format_instructions": parser.get_format_instructions()
    })

    claims = []
    seen_claims = set()

    for item in result.claims:
        claim = re.sub(
            r"\s+",
            " ",
            str(item.claim).strip()
        )

        normalized = normalize_claim(claim)

        if not normalized or normalized in seen_claims:
            continue

        if not is_complete_claim(claim):
            continue

        seen_claims.add(normalized)
        claims.append(claim)

        if len(claims) >= MAX_CLAIMS:
            break

    return claims
