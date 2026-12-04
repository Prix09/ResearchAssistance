
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from config import (
    GROQ_API_KEY,
    MODEL_NAME,
    LLM_TIMEOUT,
    MAX_SUBQUESTIONS,
    MAX_PLAN_STEPS,
    MAX_LLM_OUTPUT_TOKENS
)


class ResearchQuestions(BaseModel):
    subquestions: list[str] = Field(
        description="Focused search questions needed to answer the main query"
    )


def decompose_query(
    query,
    plan=None,
    max_subquestions=MAX_SUBQUESTIONS
):
    parser = PydanticOutputParser(
        pydantic_object=ResearchQuestions
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Break the main research question into focused search questions. "
            "Each question should investigate a distinct part of the topic. "
            "Avoid duplicates and keep the questions useful for evidence "
            "collection. Return no more than the requested number.\n"
            "{format_instructions}"
        ),
        (
            "human",
            "Main research question: {query}\n"
            "Research plan: {plan}\n"
            "Maximum number of subquestions: {max_subquestions}"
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

    result = chain.invoke({
        "query": query,
        "plan": "\n".join((plan or [])[:MAX_PLAN_STEPS]),
        "max_subquestions": max_subquestions,
        "format_instructions": parser.get_format_instructions()
    })

    return result.subquestions[:max_subquestions]
