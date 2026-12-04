
from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from config import (
    GROQ_API_KEY,
    MODEL_NAME,
    LLM_TIMEOUT,
    MAX_PLAN_STEPS,
    MAX_LLM_OUTPUT_TOKENS
)


class ResearchPlan(BaseModel):
    plan: list[str] = Field(
        description="Ordered steps for investigating the research question"
    )


def create_research_plan(query, keywords=None):
    parser = PydanticOutputParser(
        pydantic_object=ResearchPlan
    )

    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "Create a focused research plan. Include the main areas to "
            "investigate, evidence to collect, and important perspectives. "
            f"Return no more than {MAX_PLAN_STEPS} concise steps.\n"
            "{format_instructions}"
        ),
        (
            "human",
            "Research question: {query}\n"
            "Additional keywords: {keywords}"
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
        "keywords": ", ".join(keywords or []),
        "format_instructions": parser.get_format_instructions()
    })

    return result.plan[:MAX_PLAN_STEPS]
